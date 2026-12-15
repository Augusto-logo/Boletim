"""Rotas HTTP para pareamento, status e ping do WhatsApp."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from accounts.dependencies import (
    SessionDependency,
    get_current_user,
    require_super_user,
)
from accounts.models import User
from api.v1.problems import field_http_exception
from audit.config import AuditAction, AuditResult, AuditTargetType
from audit.services import (
    actor_from_user,
    mask_phone,
    record_event_safely,
    record_failure,
)
from report_cards.services import ReportCardNotFound
from whatsapp.schemas import (
    PairingRequest,
    PairingResponse,
    SendPdfRequest,
    SendPdfResponse,
    WhatsAppPingResponse,
    WhatsAppStatusResponse,
)
from whatsapp.services import (
    PairingConflict,
    WhatsAppCaptionTooLong,
    WhatsAppNotConnected,
    WhatsAppRecipientUnavailable,
    WhatsAppSendUncertain,
    WhatsAppService,
    WhatsAppUnlinkFailed,
)

router = APIRouter(
    prefix="/whatsapp",
    tags=["whatsapp"],
)


def get_whatsapp_service(request: Request) -> WhatsAppService:
    """Retorna o service WhatsApp criado no ciclo de vida da aplicacao."""
    return request.app.state.whatsapp_service  # type: ignore[no-any-return]


WhatsAppServiceDependency = Annotated[WhatsAppService, Depends(get_whatsapp_service)]


@router.post(
    "/pairing",
    response_model=PairingResponse,
)
async def request_pairing(
    payload: PairingRequest,
    service: WhatsAppServiceDependency,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> PairingResponse:
    """Inicia pareamento por telefone e retorna o codigo temporario."""
    actor = actor_from_user(super_user)
    masked_phone = mask_phone(payload.phone_number)
    try:
        code = await service.request_pairing(payload.phone_number)
    except PairingConflict as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.WHATSAPP_PAIRING,
            target_type=AuditTargetType.WHATSAPP_ACCOUNT,
            target_label=masked_phone,
            metadata={"phone": masked_phone, "reason": "conflict"},
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um pareamento pendente ou uma conta vinculada.",
        ) from error
    except ValueError as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.WHATSAPP_PAIRING,
            target_type=AuditTargetType.WHATSAPP_ACCOUNT,
            target_label=masked_phone,
            metadata={"phone": masked_phone, "reason": "invalid_phone"},
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="O número deve estar no formato E.164.",
        ) from error
    except Exception as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.WHATSAPP_PAIRING,
            target_type=AuditTargetType.WHATSAPP_ACCOUNT,
            target_label=masked_phone,
            metadata={"phone": masked_phone, "reason": "provider_error"},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível iniciar o pareamento do WhatsApp.",
        ) from error
    await record_event_safely(
        session,
        actor=actor,
        action=AuditAction.WHATSAPP_PAIRING,
        target_type=AuditTargetType.WHATSAPP_ACCOUNT,
        target_label=masked_phone,
        metadata={"phone": masked_phone},
    )
    return PairingResponse(code=code, status="pairing")


@router.get(
    "/status",
    response_model=WhatsAppStatusResponse,
    dependencies=[Depends(require_super_user)],
)
async def pairing_status(service: WhatsAppServiceDependency) -> WhatsAppStatusResponse:
    """Consulta o estado e o número institucional sem enviar mensagens."""
    current_state = await service.get_status()
    return WhatsAppStatusResponse(
        status=current_state.value, phone_number=service.phone_number
    )


@router.delete(
    "/registration",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_registration(
    service: WhatsAppServiceDependency,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> Response:
    """Desvincula o número institucional e apaga a sessão local."""
    actor = actor_from_user(super_user)
    target_label = _masked_account_label(service)
    try:
        await service.remove_registration()
    except WhatsAppUnlinkFailed as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.WHATSAPP_REMOVE,
            target_type=AuditTargetType.WHATSAPP_ACCOUNT,
            target_label=target_label,
            metadata={"reason": "provider_error"},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível desvincular o número institucional.",
        ) from error
    await record_event_safely(
        session,
        actor=actor,
        action=AuditAction.WHATSAPP_REMOVE,
        target_type=AuditTargetType.WHATSAPP_ACCOUNT,
        target_label=target_label,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/ping",
    response_model=WhatsAppPingResponse,
    responses={503: {"model": WhatsAppPingResponse}},
)
async def ping_whatsapp(
    service: WhatsAppServiceDependency,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> WhatsAppPingResponse:
    """Envia exatamente ping para o numero institucional quando conectado."""
    actor = actor_from_user(super_user)
    target_label = _masked_account_label(service)
    try:
        await service.send_ping()
    except WhatsAppNotConnected as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.WHATSAPP_TEST,
            target_type=AuditTargetType.WHATSAPP_ACCOUNT,
            target_label=target_label,
            metadata={"reason": "not_connected"},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O WhatsApp não está conectado.",
        ) from error
    except Exception as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.WHATSAPP_TEST,
            target_type=AuditTargetType.WHATSAPP_ACCOUNT,
            target_label=target_label,
            metadata={"reason": "provider_error"},
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="O WhatsApp não aceitou o envio do teste.",
        ) from error
    await record_event_safely(
        session,
        actor=actor,
        action=AuditAction.WHATSAPP_TEST,
        target_type=AuditTargetType.WHATSAPP_ACCOUNT,
        target_label=target_label,
    )
    return WhatsAppPingResponse(status="sent", message="ping")


@router.post("/send-pdf", response_model=SendPdfResponse)
async def send_pdf(
    payload: SendPdfRequest,
    session: SessionDependency,
    service: WhatsAppServiceDependency,
    user: Annotated[User, Depends(get_current_user)],
) -> SendPdfResponse:
    """Envia um PDF de boletim a um único telefone por solicitação."""
    actor = actor_from_user(user)
    masked_phone = mask_phone(payload.phone)
    fallback_label = f"Boletim {payload.report_card_id}"
    try:
        pdf = await service.send_pdf(session, payload.report_card_id, payload.phone)
    except WhatsAppCaptionTooLong as error:
        raise field_http_exception(
            422,
            "report_card_id",
            "O nome do aluno é longo demais para a legenda do WhatsApp.",
        ) from error
    except WhatsAppNotConnected as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.REPORT_CARD_SEND,
            target_type=AuditTargetType.REPORT_CARD,
            target_id=payload.report_card_id,
            target_label=fallback_label,
            metadata={"phone": masked_phone, "reason": "not_connected"},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O WhatsApp não está conectado.",
        ) from error
    except ReportCardNotFound as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.REPORT_CARD_SEND,
            target_type=AuditTargetType.REPORT_CARD,
            target_id=payload.report_card_id,
            target_label=fallback_label,
            metadata={"phone": masked_phone, "reason": "report_card_not_found"},
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Boletim individual não encontrado.",
        ) from error
    except WhatsAppRecipientUnavailable as error:
        await record_event_safely(
            session,
            actor=actor,
            action=AuditAction.REPORT_CARD_SEND,
            target_type=AuditTargetType.REPORT_CARD,
            target_id=payload.report_card_id,
            target_label=fallback_label,
            result=AuditResult.FAILURE,
            metadata={"phone": masked_phone, "reason": "recipient_not_found"},
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Este número não foi localizado no WhatsApp. "
                "Confira o DDD e o número do destinatário."
            ),
        ) from error
    except WhatsAppSendUncertain as error:
        await record_event_safely(
            session,
            actor=actor,
            action=AuditAction.REPORT_CARD_SEND,
            target_type=AuditTargetType.REPORT_CARD,
            target_id=payload.report_card_id,
            target_label=error.display_name or fallback_label,
            result=AuditResult.UNCERTAIN,
            metadata={"phone": masked_phone, "reason": "provider_no_confirmation"},
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "O WhatsApp não confirmou o envio do boletim; "
                "não repita automaticamente."
            ),
        ) from error
    except Exception as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.REPORT_CARD_SEND,
            target_type=AuditTargetType.REPORT_CARD,
            target_id=payload.report_card_id,
            target_label=fallback_label,
            metadata={"phone": masked_phone, "reason": "unexpected_error"},
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "O WhatsApp não confirmou o envio do boletim; "
                "não repita automaticamente."
            ),
        ) from error

    await record_event_safely(
        session,
        actor=actor,
        action=AuditAction.REPORT_CARD_SEND,
        target_type=AuditTargetType.REPORT_CARD,
        target_id=payload.report_card_id,
        target_label=pdf.display_name,
        metadata={"phone": masked_phone},
    )
    return SendPdfResponse(status="sent")


def _masked_account_label(service: WhatsAppService) -> str:
    """Return a safe snapshot for the institutional account target."""
    if service.phone_number is None:
        return "Conta institucional"
    return mask_phone(service.phone_number)
