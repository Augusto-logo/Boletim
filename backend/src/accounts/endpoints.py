"""Authentication and user management endpoints."""

import ipaddress
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from accounts.auth_http import (
    clear_refresh_cookie,
    is_secure_request,
    require_same_origin,
    set_refresh_cookie,
)
from accounts.config import REFRESH_COOKIE_NAME
from accounts.dependencies import (
    SessionDependency,
    get_authenticated_user,
    get_current_user,
    require_super_user,
)
from accounts.models import User
from accounts.presenters import user_response
from accounts.schemas import (
    InitialPasswordSet,
    PasswordChange,
    ProfileUpdate,
    TokenResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from accounts.security import create_access_token
from accounts.services import (
    CurrentPasswordInvalid,
    InitialPasswordAlreadySet,
    InvalidCredentials,
    InvalidSession,
    SuperUserImmutable,
    UserDeletionForbidden,
    UsernameAlreadyExists,
    UserNotFound,
    account_update_action,
    authenticate,
    change_password,
    clear_login_throttle,
    create_auth_session,
    create_user,
    deactivate_user,
    get_user,
    list_users,
    login_throttle_key,
    login_throttle_remaining_seconds,
    login_throttle_username_hash,
    permanently_delete_user,
    reactivate_user,
    record_failed_login,
    revoke_auth_session,
    rotate_auth_session,
    set_initial_password,
    update_profile,
    update_user,
)
from api.v1.problems import field_http_exception
from audit.config import AuditAction, AuditTargetType
from audit.services import actor_from_user, record_failure

auth_router = APIRouter(prefix="/auth", tags=["authentication"])
users_router = APIRouter(
    prefix="/accounts/users",
    tags=["accounts"],
    dependencies=[Depends(require_super_user)],
)
profile_router = APIRouter(prefix="/accounts/profile", tags=["profile"])


@profile_router.get("/me", response_model=UserResponse)
async def own_profile(
    session: SessionDependency,
    user: Annotated[User, Depends(get_authenticated_user)],
) -> UserResponse:
    return user_response(user)


@profile_router.patch("/me", response_model=UserResponse)
async def update_own_profile(
    data: ProfileUpdate,
    session: SessionDependency,
    user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    if not user.is_super_user and not user.is_first_password_changed:
        raise HTTPException(
            status_code=403, detail="É necessário definir a senha inicial."
        )
    try:
        updated = await update_profile(session, user, data)
        return user_response(updated)
    except UsernameAlreadyExists as error:
        raise field_http_exception(
            409, "username", "Este username já está em uso."
        ) from error
    except SuperUserImmutable as error:
        raise field_http_exception(
            409, "username", "O username do Superusuário não pode ser alterado."
        ) from error


@profile_router.post("/set-password", response_model=UserResponse)
async def set_own_initial_password(
    data: InitialPasswordSet,
    session: SessionDependency,
    user: Annotated[User, Depends(get_authenticated_user)],
) -> UserResponse:
    try:
        updated = await set_initial_password(session, user, data.password)
        return user_response(updated)
    except InitialPasswordAlreadySet as error:
        raise HTTPException(
            status_code=409, detail="A senha inicial já foi definida."
        ) from error


@profile_router.post("/change-password", response_model=UserResponse)
async def change_own_password(
    data: PasswordChange,
    session: SessionDependency,
    user: Annotated[User, Depends(get_authenticated_user)],
) -> UserResponse:
    try:
        updated = await change_password(
            session,
            user,
            data.current_password,
            data.new_password,
        )
        return user_response(updated)
    except CurrentPasswordInvalid as error:
        raise field_http_exception(
            400, "current_password", "A senha atual está incorreta."
        ) from error


@auth_router.post("/token", response_model=TokenResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDependency,
    response: Response,
    request: Request,
    remember_me: bool = False,
) -> TokenResponse:
    require_same_origin(request)
    key_hash = login_throttle_key(form_data.username, _client_ip(request))
    username_hash = login_throttle_username_hash(form_data.username)
    remaining_seconds = await login_throttle_remaining_seconds(session, key_hash)
    if remaining_seconds:
        raise _login_throttled_exception(remaining_seconds)
    try:
        user = await authenticate(session, form_data.username, form_data.password)
    except InvalidCredentials as error:
        await record_failed_login(session, key_hash, username_hash)
        remaining_seconds = await login_throttle_remaining_seconds(session, key_hash)
        if remaining_seconds:
            raise _login_throttled_exception(remaining_seconds) from error
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    await clear_login_throttle(session, key_hash)
    if user.id is None:
        raise HTTPException(
            status_code=500, detail="Não foi possível concluir a operação."
        )
    auth_session, refresh_token = await create_auth_session(session, user, remember_me)
    set_refresh_cookie(
        response,
        refresh_token,
        remember_me,
        secure=is_secure_request(request),
        expires_at=auth_session.expires_at,
    )
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=create_access_token(user.id, auth_session.id))


def _login_throttled_exception(remaining_seconds: int) -> HTTPException:
    remaining_minutes = max(1, (remaining_seconds + 59) // 60)
    minute_label = "minuto" if remaining_minutes == 1 else "minutos"
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=(
            "Limite de tentativas atingido. Aguarde "
            f"{remaining_minutes} {minute_label} antes de tentar novamente."
        ),
        headers={"Retry-After": str(remaining_seconds)},
    )


def _client_ip(request: Request) -> str:
    """Use Nginx's overwritten X-Real-IP header, falling back to the peer."""
    forwarded = request.headers.get("x-real-ip")
    peer = request.client.host if request.client is not None else "unknown"
    candidate = forwarded.strip() if forwarded else peer
    try:
        return ipaddress.ip_address(candidate).compressed
    except ValueError:
        try:
            return ipaddress.ip_address(peer).compressed
        except ValueError:
            return "unknown"


@auth_router.post("/refresh", response_model=TokenResponse)
async def refresh_session(
    request: Request,
    response: Response,
    session: SessionDependency,
) -> TokenResponse:
    require_same_origin(request, required=True)
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if refresh_token is None:
        raise HTTPException(
            status_code=401, detail="A sessão expirou. Entre novamente."
        )
    try:
        auth_session, user, next_token = await rotate_auth_session(
            session, refresh_token
        )
    except InvalidSession as error:
        clear_refresh_cookie(response, secure=is_secure_request(request))
        raise HTTPException(
            status_code=401, detail="A sessão expirou. Entre novamente."
        ) from error
    if user.id is None:
        raise HTTPException(
            status_code=401, detail="A sessão expirou. Entre novamente."
        )
    set_refresh_cookie(
        response,
        next_token,
        auth_session.remember_me,
        secure=is_secure_request(request),
        expires_at=auth_session.expires_at,
    )
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=create_access_token(user.id, auth_session.id))


@auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    session: SessionDependency,
) -> Response:
    require_same_origin(request, required=True)
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if refresh_token is not None:
        await revoke_auth_session(session, refresh_token)
    clear_refresh_cookie(response, secure=is_secure_request(request))
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@users_router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    data: UserCreate,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> UserResponse:
    actor = actor_from_user(super_user)
    try:
        user = await create_user(session, data, actor)
        return user_response(user)
    except UsernameAlreadyExists as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.ACCOUNT_CREATE,
            target_type=AuditTargetType.USER,
            target_label=data.username,
            metadata={"reason": "username_conflict"},
        )
        raise field_http_exception(
            409, "username", "Este username já está em uso."
        ) from error


@users_router.get("", response_model=list[UserResponse])
async def users(
    session: SessionDependency, include_deleted: bool = False
) -> list[UserResponse]:
    user_list = await list_users(session, include_deleted=include_deleted)
    return [user_response(user) for user in user_list]


@users_router.get("/{user_id}", response_model=UserResponse)
async def user_by_id(user_id: int, session: SessionDependency) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        return user_response(user)
    except UserNotFound as error:
        raise HTTPException(
            status_code=404, detail="Usuário não encontrado."
        ) from error


@users_router.patch("/{user_id}", response_model=UserResponse)
async def update_account(
    user_id: int,
    data: UserUpdate,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> UserResponse:
    try:
        user = await get_user(session, user_id)
    except UserNotFound as error:
        raise HTTPException(
            status_code=404, detail="Usuário não encontrado."
        ) from error
    action = account_update_action(data.model_dump(exclude_unset=True))
    actor = actor_from_user(super_user)
    target_id = user.id
    target_label = user.username
    try:
        updated = await update_user(session, user, data, actor)
        return user_response(updated)
    except UsernameAlreadyExists as error:
        await record_failure(
            session,
            actor=actor,
            action=action,
            target_type=AuditTargetType.USER,
            target_id=target_id,
            target_label=target_label,
            metadata={"reason": "username_conflict"},
        )
        raise field_http_exception(
            409, "username", "Este username já está em uso."
        ) from error
    except SuperUserImmutable as error:
        await record_failure(
            session,
            actor=actor,
            action=action,
            target_type=AuditTargetType.USER,
            target_id=target_id,
            target_label=target_label,
            metadata={"reason": "protected_field"},
        )
        raise field_http_exception(
            409, "username", "O username do Superusuário não pode ser alterado."
        ) from error


@users_router.delete("/{user_id}", response_model=UserResponse)
async def deactivate_account(
    user_id: int,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> UserResponse:
    try:
        user = await get_user(session, user_id)
    except UserNotFound as error:
        raise HTTPException(
            status_code=404, detail="Usuário não encontrado."
        ) from error
    actor = actor_from_user(super_user)
    target_id = user.id
    target_label = user.username
    try:
        user = await deactivate_user(session, user, actor)
        return user_response(user)
    except UserDeletionForbidden as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.ACCOUNT_DEACTIVATE,
            target_type=AuditTargetType.USER,
            target_id=target_id,
            target_label=target_label,
            metadata={"reason": "protected_account"},
        )
        raise HTTPException(
            status_code=409,
            detail="O Superusuário e a própria conta não podem ser desativados.",
        ) from error


@users_router.delete("/{user_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
async def permanently_delete_account(
    user_id: int,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> Response:
    try:
        user = await get_user(session, user_id)
    except UserNotFound as error:
        raise HTTPException(
            status_code=404, detail="Usuário não encontrado."
        ) from error
    actor = actor_from_user(super_user)
    target_id = user.id
    target_label = user.username
    try:
        await permanently_delete_user(session, user, actor)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except UserDeletionForbidden as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.ACCOUNT_DELETE,
            target_type=AuditTargetType.USER,
            target_id=target_id,
            target_label=target_label,
            metadata={"reason": "protected_account"},
        )
        raise HTTPException(
            status_code=409,
            detail="O Superusuário e a própria conta não podem ser excluídos.",
        ) from error


@users_router.post("/{user_id}/reactivate", response_model=UserResponse)
async def reactivate_account(
    user_id: int,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        actor = actor_from_user(super_user)
        user = await reactivate_user(session, user, actor)
        return user_response(user)
    except UserNotFound as error:
        raise HTTPException(
            status_code=404, detail="Usuário não encontrado."
        ) from error
