"""Authentication and user management endpoints."""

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
    require_administrator,
)
from accounts.models import User
from accounts.presenters import user_response
from accounts.schemas import (
    InitialPasswordSet,
    ProfileUpdate,
    TokenResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from accounts.security import create_access_token
from accounts.services import (
    InitialPasswordAlreadySet,
    InvalidCourseAssignment,
    InvalidCredentials,
    InvalidSession,
    SuperUserImmutable,
    UserDeletionForbidden,
    UsernameAlreadyExists,
    UserNotFound,
    authenticate,
    create_auth_session,
    create_user,
    delete_user,
    get_user,
    list_users,
    reactivate_user,
    revoke_auth_session,
    rotate_auth_session,
    set_initial_password,
    update_profile,
    update_user,
)

auth_router = APIRouter(prefix="/auth", tags=["authentication"])
users_router = APIRouter(
    prefix="/accounts/users",
    tags=["accounts"],
    dependencies=[Depends(require_administrator)],
)
profile_router = APIRouter(prefix="/accounts/profile", tags=["profile"])


@profile_router.get("/me", response_model=UserResponse)
async def own_profile(
    session: SessionDependency,
    user: Annotated[User, Depends(get_authenticated_user)],
) -> UserResponse:
    return await user_response(session, user)


@profile_router.patch("/me", response_model=UserResponse)
async def update_own_profile(
    data: ProfileUpdate,
    session: SessionDependency,
    user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    if not user.is_super_user and not user.is_first_password_changed:
        raise HTTPException(status_code=403, detail="Initial password must be set")
    try:
        updated = await update_profile(session, user, data)
        return await user_response(session, updated)
    except UsernameAlreadyExists as error:
        raise HTTPException(
            status_code=409, detail="Username already exists"
        ) from error
    except SuperUserImmutable as error:
        raise HTTPException(
            status_code=409, detail="The super-user username is immutable"
        ) from error


@profile_router.post("/set-password", response_model=UserResponse)
async def set_own_initial_password(
    data: InitialPasswordSet,
    session: SessionDependency,
    user: Annotated[User, Depends(get_authenticated_user)],
) -> UserResponse:
    try:
        updated = await set_initial_password(session, user, data.password)
        return await user_response(session, updated)
    except InitialPasswordAlreadySet as error:
        raise HTTPException(
            status_code=409, detail="Initial password has already been set"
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


@auth_router.post("/refresh", response_model=TokenResponse)
async def refresh_session(
    request: Request,
    response: Response,
    session: SessionDependency,
) -> TokenResponse:
    require_same_origin(request, required=True)
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if refresh_token is None:
        raise HTTPException(status_code=401, detail="Session expired")
    try:
        auth_session, user, next_token = await rotate_auth_session(
            session, refresh_token
        )
    except InvalidSession as error:
        clear_refresh_cookie(response, secure=is_secure_request(request))
        raise HTTPException(status_code=401, detail="Session expired") from error
    if user.id is None:
        raise HTTPException(status_code=401, detail="Session expired")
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
) -> UserResponse:
    try:
        user = await create_user(session, data)
        return await user_response(session, user)
    except UsernameAlreadyExists as error:
        raise HTTPException(
            status_code=409, detail="Username already exists"
        ) from error
    except InvalidCourseAssignment as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@users_router.get("", response_model=list[UserResponse])
async def users(session: SessionDependency) -> list[UserResponse]:
    user_list = await list_users(session)
    return [await user_response(session, user) for user in user_list]


@users_router.get("/{user_id}", response_model=UserResponse)
async def user_by_id(user_id: int, session: SessionDependency) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        return await user_response(session, user)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error


@users_router.patch("/{user_id}", response_model=UserResponse)
async def update_account(
    user_id: int, data: UserUpdate, session: SessionDependency
) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        user = await update_user(session, user, data)
        return await user_response(session, user)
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
    except InvalidCourseAssignment as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@users_router.delete("/{user_id}", response_model=UserResponse)
async def delete_account(
    user_id: int,
    session: SessionDependency,
    administrator: Annotated[User, Depends(require_administrator)],
) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        user = await delete_user(session, user, administrator)
        return await user_response(session, user)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error
    except UserDeletionForbidden as error:
        raise HTTPException(
            status_code=409,
            detail="The super-user and the current administrator cannot be deleted",
        ) from error


@users_router.post("/{user_id}/reactivate", response_model=UserResponse)
async def reactivate_account(user_id: int, session: SessionDependency) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        user = await reactivate_user(session, user)
        return await user_response(session, user)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error
