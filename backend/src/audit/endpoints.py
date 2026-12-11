"""Read-only HTTP endpoints for consulting the audit trail."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from accounts.dependencies import SessionDependency, require_super_user
from api.v1.problems import field_http_exception
from audit.config import (
    AUDIT_ACTION_LABELS,
    AUDIT_RESULT_LABELS,
    AUDIT_TARGET_TYPE_LABELS,
    AuditAction,
    AuditResult,
    AuditTargetType,
)
from audit.schemas import (
    AuditEventPage,
    AuditEventResponse,
    AuditOption,
    AuditOptionsResponse,
)
from audit.services import AuditDateRangeInvalid, list_audit_events, page_count

router = APIRouter(
    prefix="/audit-events",
    tags=["audit"],
    dependencies=[Depends(require_super_user)],
)


@router.get(
    "",
    response_model=AuditEventPage,
    summary="Lista os eventos de auditoria",
)
async def audit_events(
    session: SessionDependency,
    page: Annotated[
        int,
        Query(ge=1, description="Página da listagem, começando em 1."),
    ] = 1,
    page_size: Annotated[
        int,
        Query(ge=1, le=100, description="Quantidade de eventos por página (1 a 100)."),
    ] = 25,
    actor: Annotated[
        str | None,
        Query(
            max_length=255, description="Busca textual por username ou nome do ator."
        ),
    ] = None,
    action: Annotated[
        AuditAction | None,
        Query(description="Filtra por uma ação registrada."),
    ] = None,
    result: Annotated[
        AuditResult | None,
        Query(description="Filtra pelo resultado da operação."),
    ] = None,
    target_type: Annotated[
        AuditTargetType | None,
        Query(description="Filtra pelo tipo de alvo do evento."),
    ] = None,
    date_from: Annotated[
        date | None,
        Query(description="Data inicial inclusiva no formato ISO (AAAA-MM-DD)."),
    ] = None,
    date_to: Annotated[
        date | None,
        Query(description="Data final inclusiva no formato ISO (AAAA-MM-DD)."),
    ] = None,
    q: Annotated[
        str | None,
        Query(
            max_length=255,
            description="Busca textual no rótulo do alvo e nos dados do ator.",
        ),
    ] = None,
) -> AuditEventPage:
    """Return a page of immutable events, ordered from the most recent."""
    try:
        events, total = await list_audit_events(
            session,
            page=page,
            page_size=page_size,
            actor=actor,
            action=action,
            result=result,
            target_type=target_type,
            date_from=date_from,
            date_to=date_to,
            query=q,
        )
    except AuditDateRangeInvalid as error:
        raise field_http_exception(
            422,
            "date_to",
            "A data final deve ser posterior ou igual à data inicial.",
        ) from error

    return AuditEventPage(
        items=[AuditEventResponse.model_validate(event) for event in events],
        page=page,
        page_size=page_size,
        total=total,
        pages=page_count(total, page_size),
    )


@router.get(
    "/options",
    response_model=AuditOptionsResponse,
    summary="Lista as opções de filtro da auditoria",
)
async def audit_event_options() -> AuditOptionsResponse:
    """Expose the closed action, result, and target vocabularies."""
    return AuditOptionsResponse(
        actions=[
            AuditOption(value=value.value, label=AUDIT_ACTION_LABELS[value])
            for value in AuditAction
        ],
        results=[
            AuditOption(value=value.value, label=AUDIT_RESULT_LABELS[value])
            for value in AuditResult
        ],
        target_types=[
            AuditOption(value=value.value, label=AUDIT_TARGET_TYPE_LABELS[value])
            for value in AuditTargetType
        ],
    )
