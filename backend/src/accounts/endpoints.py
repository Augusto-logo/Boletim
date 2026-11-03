"""Authentication and user management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from accounts.dependencies import (
    SessionDependency,
    require_administrator,
)
from accounts.models import User
from accounts.schemas import TokenResponse, UserCreate, UserResponse, UserUpdate
from accounts.security import create_access_token
from accounts.services import (
    InvalidCredentials,
    SuperUserImmutable,
    UserDeletionForbidden,
    UsernameAlreadyExists,
    UserNotFound,
    authenticate,
    create_user,
    delete_user,
    get_user,
    list_users,
    reactivate_user,
    update_user,
)

auth_router = APIRouter(prefix="/auth", tags=["authentication"])
users_router = APIRouter(
    prefix="/accounts/users",
    tags=["accounts"],
    dependencies=[Depends(require_administrator)],
)


@auth_router.post("/token", response_model=TokenResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDependency,
) -> TokenResponse:
    try:
        user = await authenticate(session, form_data.username, form_data.password)
    except InvalidCredentials as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    if user.id is None:
        raise HTTPException(status_code=500, detail="User record has no ID")
    return TokenResponse(access_token=create_access_token(user.id))


@users_router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    data: UserCreate,
    session: SessionDependency,
) -> User:
    try:
        return await create_user(session, data)
    except UsernameAlreadyExists as error:
        raise HTTPException(
            status_code=409, detail="Username already exists"
        ) from error


@users_router.get("", response_model=list[UserResponse])
async def users(session: SessionDependency) -> list[User]:
    return await list_users(session)


@users_router.get("/{user_id}", response_model=UserResponse)
async def user_by_id(user_id: int, session: SessionDependency) -> User:
    try:
        return await get_user(session, user_id)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error


@users_router.patch("/{user_id}", response_model=UserResponse)
async def update_account(
    user_id: int, data: UserUpdate, session: SessionDependency
) -> User:
    try:
        user = await get_user(session, user_id)
        return await update_user(session, user, data)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error
    except UsernameAlreadyExists as error:
        raise HTTPException(
            status_code=409, detail="Username already exists"
        ) from error
    except SuperUserImmutable as error:
        raise HTTPException(
            status_code=409,
            detail="The super-user can only have its password changed",
        ) from error


@users_router.delete("/{user_id}", response_model=UserResponse)
async def delete_account(
    user_id: int,
    session: SessionDependency,
    administrator: Annotated[User, Depends(require_administrator)],
) -> User:
    try:
        user = await get_user(session, user_id)
        return await delete_user(session, user, administrator)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error
    except UserDeletionForbidden as error:
        raise HTTPException(
            status_code=409,
            detail="The super-user and the current administrator cannot be deleted",
        ) from error


@users_router.post("/{user_id}/reactivate", response_model=UserResponse)
async def reactivate_account(user_id: int, session: SessionDependency) -> User:
    try:
        user = await get_user(session, user_id)
        return await reactivate_user(session, user)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error
