from fastapi import APIRouter, Depends, HTTPException, Request, Response

from api.v1.auth.schemas import (
    LoginRequest,
    PasswordChangeRequest,
    ProfileUpdateRequest,
    UserResponse,
)
from api.v1.auth.service import change_password, login_user, logout_user, update_admin_profile
from api.v1.dependencies import current_user
from core.accounts.models import AuditEvent, User

router = APIRouter(prefix="/auth", tags=["authentication"])
AUTHENTICATED_USER = Depends(current_user)


def user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.pk,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        must_change_password=user.must_change_password,
        is_active=user.is_active,
    )


@router.post("/login", response_model=UserResponse)
def login_endpoint(payload: LoginRequest, request: Request):
    return user_response(login_user(request, payload.username, payload.password))


@router.get("/me", response_model=UserResponse)
def me(user: User = AUTHENTICATED_USER):
    return user_response(user)


@router.post("/logout", status_code=204)
def logout_endpoint(request: Request, user: User = AUTHENTICATED_USER):
    logout_user(request)
    return Response(status_code=204)


@router.post("/password", response_model=UserResponse)
def password_endpoint(
    payload: PasswordChangeRequest,
    request: Request,
    user: User = AUTHENTICATED_USER,
):
    change_password(request, user, payload.new_password)
    user.refresh_from_db()
    return user_response(user)


@router.get("/profile")
def profile(user: User = AUTHENTICATED_USER):
    if user.role != User.Role.ADMINISTRATOR:
        raise HTTPException(status_code=403, detail="Acesso restrito ao Administrador.")
    return {"display_name": user.display_name, "whatsapp_number": user.whatsapp_number}


@router.put("/profile")
def profile_update(
    payload: ProfileUpdateRequest,
    user: User = AUTHENTICATED_USER,
):
    if user.role != User.Role.ADMINISTRATOR:
        raise HTTPException(status_code=403, detail="Acesso restrito ao Administrador.")
    updated = update_admin_profile(user, payload.display_name, payload.whatsapp_number)
    AuditEvent.objects.create(
        actor=user,
        action="update_admin_profile",
        entity_type="User",
        entity_id=str(user.pk),
        details={"display_name": updated.display_name},
    )
    return {"display_name": updated.display_name, "whatsapp_number": updated.whatsapp_number}
