"""Authentication and user management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from accounts.dependencies import (
    SessionDependency,
    get_current_user,
    require_administrator,
)
from accounts.models import User
from accounts.schemas import (
    ProfileUpdate,
    TokenResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from accounts.security import create_access_token
from accounts.services import (
    InvalidCourseAssignment,
    InvalidCredentials,
    SuperUserImmutable,
    UserDeletionForbidden,
    UsernameAlreadyExists,
    UserNotFound,
    authenticate,
    create_user,
    delete_user,
    get_user,
    list_course_ids_for_user,
    list_users,
    reactivate_user,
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


async def _user_response(session: SessionDependency, user: User) -> UserResponse:
    response = UserResponse.model_validate(user)
    if user.id is not None:
        response.course_ids = await list_course_ids_for_user(session, user.id)
    return response


@profile_router.get("/me", response_model=UserResponse)
async def own_profile(
    session: SessionDependency,
    user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    return await _user_response(session, user)


@profile_router.patch("/me", response_model=UserResponse)
async def update_own_profile(
    data: ProfileUpdate,
    session: SessionDependency,
    user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    try:
        updated = await update_profile(session, user, data)
        return await _user_response(session, updated)
    except UsernameAlreadyExists as error:
        raise HTTPException(
            status_code=409, detail="Username already exists"
        ) from error
    except SuperUserImmutable as error:
        raise HTTPException(
            status_code=409, detail="The super-user username is immutable"
        ) from error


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
) -> UserResponse:
    try:
        user = await create_user(session, data)
        return await _user_response(session, user)
    except UsernameAlreadyExists as error:
        raise HTTPException(
            status_code=409, detail="Username already exists"
        ) from error
    except InvalidCourseAssignment as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@users_router.get("", response_model=list[UserResponse])
async def users(session: SessionDependency) -> list[UserResponse]:
    user_list = await list_users(session)
    return [await _user_response(session, user) for user in user_list]


@users_router.get("/{user_id}", response_model=UserResponse)
async def user_by_id(user_id: int, session: SessionDependency) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        return await _user_response(session, user)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error


@users_router.patch("/{user_id}", response_model=UserResponse)
async def update_account(
    user_id: int, data: UserUpdate, session: SessionDependency
) -> UserResponse:
    try:
        user = await get_user(session, user_id)
        user = await update_user(session, user, data)
        return await _user_response(session, user)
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
        return await _user_response(session, user)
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
        return await _user_response(session, user)
    except UserNotFound as error:
        raise HTTPException(status_code=404, detail="User not found") from error
