"""Reusable authentication and authorization dependencies."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import AccountRole, User
from accounts.security import decode_access_token
from accounts.services import UserNotFound, get_active_auth_session, get_user
from core.database import get_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)
SessionDependency = Annotated[AsyncSession, Depends(get_session)]


async def get_authenticated_user(
    request: Request,
    token: Annotated[str | None, Depends(oauth2_scheme)],
    session: SessionDependency,
) -> User:
    """Authenticate without enforcing initial-password completion."""
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A sessão expirou. Entre novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token_subject = decode_access_token(token)
    if token_subject is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A sessão expirou. Entre novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id, session_id = token_subject
    try:
        user = await get_user(session, user_id)
        auth_session = await get_active_auth_session(session, session_id, user_id)
        if user.is_deleted or auth_session is None:
            raise UserNotFound
        request.state.auth_session_id = auth_session.id
        request.state.auth_activity_bind = session.bind
        return user
    except UserNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A sessão expirou. Entre novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


async def get_current_user(
    user: Annotated[User, Depends(get_authenticated_user)],
) -> User:
    if not user.is_super_user and not user.is_first_password_changed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="É necessário definir a senha inicial.",
        )
    return user


async def require_administrator(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    if user.role != AccountRole.ADMINISTRATOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito ao Administrador.",
        )
    return user
