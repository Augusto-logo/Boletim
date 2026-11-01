from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from fastapi import APIRouter, Depends, HTTPException

from api.v1.auth.schemas import (
    ProfessorCreateRequest,
    ProfessorPasswordResetRequest,
    ProfessorResponse,
    ProfessorUpdateRequest,
)
from api.v1.dependencies import current_user
from core.accounts.models import AuditEvent, User
from core.accounts.session_utils import invalidate_user_sessions

router = APIRouter(prefix="/admin", tags=["administrator"])
CURRENT_USER = Depends(current_user)


def administrator(user: User = CURRENT_USER) -> User:
    if user.role != User.Role.ADMINISTRATOR or not user.is_superuser:
        raise HTTPException(403, "Acesso restrito ao Administrador.")
    return user


ADMINISTRATOR = Depends(administrator)


def professor_response(user: User) -> ProfessorResponse:
    return ProfessorResponse(
        id=user.pk,
        username=user.username,
        display_name=user.display_name,
        whatsapp_number=user.whatsapp_number,
        is_active=user.is_active,
    )


def record(actor: User, action: str, user: User, details=None):
    AuditEvent.objects.create(
        actor=actor,
        action=action,
        entity_type="User",
        entity_id=str(user.pk),
        details=details or {},
    )


@router.get("/dashboard")
def dashboard(user: User = ADMINISTRATOR):
    return {"professor_count": User.objects.filter(role=User.Role.PROFESSOR).count()}


@router.get("/professors", response_model=list[ProfessorResponse])
def list_professors(user: User = ADMINISTRATOR):
    professors = User.objects.filter(role=User.Role.PROFESSOR).order_by("display_name", "username")
    return [professor_response(item) for item in professors]


@router.post("/professors", response_model=ProfessorResponse, status_code=201)
def create_professor(payload: ProfessorCreateRequest, actor: User = ADMINISTRATOR):
    candidate = User(username=payload.username, display_name=payload.display_name)
    try:
        validate_password(payload.password, candidate)
    except ValidationError as error:
        raise HTTPException(422, detail=list(error.messages)) from error
    try:
        professor = User(
            username=payload.username,
            display_name=payload.display_name,
            whatsapp_number=payload.whatsapp_number,
            role=User.Role.PROFESSOR,
            must_change_password=True,
        )
        professor.set_password(payload.password)
        professor.save()
    except (ValidationError, ValueError) as error:
        raise HTTPException(422, detail=getattr(error, "messages", [str(error)])) from error
    except IntegrityError as error:
        raise HTTPException(409, "Usuário ou telefone já cadastrado.") from error
    record(actor, "create_professor", professor)
    return professor_response(professor)


@router.put("/professors/{professor_id}", response_model=ProfessorResponse)
def update_professor(
    professor_id: int,
    payload: ProfessorUpdateRequest,
    actor: User = ADMINISTRATOR,
):
    professor = User.objects.filter(pk=professor_id, role=User.Role.PROFESSOR).first()
    if not professor:
        raise HTTPException(404, "Professor não encontrado.")
    was_active = professor.is_active
    professor.username = payload.username
    professor.display_name = payload.display_name
    professor.whatsapp_number = payload.whatsapp_number
    professor.is_active = payload.is_active
    try:
        professor.username = payload.username.strip().lower()
        professor.display_name = payload.display_name.strip()
        professor.whatsapp_number = payload.whatsapp_number
        professor.is_active = payload.is_active
        professor.full_clean(exclude={"password", "last_login"})
        professor.save()
    except ValidationError as error:
        raise HTTPException(422, detail=list(error.messages)) from error
    except IntegrityError as error:
        raise HTTPException(409, "Usuário ou telefone já cadastrado.") from error
    if was_active and not professor.is_active:
        invalidate_user_sessions(professor)
        action = "deactivate_professor"
    elif not was_active and professor.is_active:
        action = "reactivate_professor"
    else:
        action = "update_professor"
    record(actor, action, professor)
    return professor_response(professor)


@router.post("/professors/{professor_id}/password", status_code=204)
def reset_professor_password(
    professor_id: int,
    payload: ProfessorPasswordResetRequest,
    actor: User = ADMINISTRATOR,
):
    professor = User.objects.filter(pk=professor_id, role=User.Role.PROFESSOR).first()
    if not professor:
        raise HTTPException(404, "Professor não encontrado.")
    try:
        validate_password(payload.password, professor)
    except ValidationError as error:
        raise HTTPException(422, detail=list(error.messages)) from error
    professor.set_password(payload.password)
    professor.must_change_password = True
    professor.save(update_fields=["password", "must_change_password"])
    invalidate_user_sessions(professor)
    record(actor, "reset_professor_password", professor)


@router.get("/health")
def admin_health(user: User = ADMINISTRATOR):
    return {"status": "ok"}
