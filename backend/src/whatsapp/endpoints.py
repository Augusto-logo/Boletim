"""Rotas HTTP para pareamento, status e ping do WhatsApp."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from accounts.dependencies import SessionDependency, require_administrator
from report_cards.services import ReportCardNotFound
from whatsapp.schemas import (
    PairingRequest,
    PairingResponse,
    SendPdfRequest,
    SendPdfResponse,
    WhatsAppPingResponse,
    WhatsAppStatusResponse,
)
from whatsapp.services import PairingConflict, WhatsAppNotConnected, WhatsAppService

router = APIRouter(
    prefix="/whatsapp",
    tags=["whatsapp"],
    dependencies=[Depends(require_administrator)],
)


def get_whatsapp_service(request: Request) -> WhatsAppService:
    """Retorna o service WhatsApp criado no ciclo de vida da aplicacao."""
    return request.app.state.whatsapp_service  # type: ignore[no-any-return]


WhatsAppServiceDependency = Annotated[WhatsAppService, Depends(get_whatsapp_service)]


@router.post("/pairing", response_model=PairingResponse)
async def request_pairing(
    payload: PairingRequest, service: WhatsAppServiceDependency
) -> PairingResponse:
    """Inicia pareamento por telefone e retorna o codigo temporario."""
    try:
        code = await service.request_pairing(payload.phone_number)
    except PairingConflict as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um pareamento pendente ou uma conta vinculada",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Número deve estar em formato E.164",
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível iniciar o pareamento WhatsApp",
        ) from error
    return PairingResponse(code=code, status="pairing")


@router.get("/status", response_model=WhatsAppStatusResponse)
async def pairing_status(service: WhatsAppServiceDependency) -> WhatsAppStatusResponse:
    """Consulta o estado sem iniciar envio de mensagens."""
    current_state = await service.get_status()
    return WhatsAppStatusResponse(status=current_state.value)


@router.post(
    "/ping",
    response_model=WhatsAppPingResponse,
    responses={503: {"model": WhatsAppPingResponse}},
)
async def ping_whatsapp(
    service: WhatsAppServiceDependency,
) -> WhatsAppPingResponse:
    """Envia exatamente ping para o numero institucional quando conectado."""
    try:
        await service.send_ping()
    except WhatsAppNotConnected as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp não está conectado",
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="WhatsApp não aceitou o envio do ping",
        ) from error
    return WhatsAppPingResponse(status="sent", message="ping")


@router.post("/send-pdf", response_model=SendPdfResponse)
async def send_pdf(
    payload: SendPdfRequest,
    session: SessionDependency,
    service: WhatsAppServiceDependency,
) -> SendPdfResponse:
    """Envia um PDF de boletim a um único telefone por solicitação."""
    try:
        await service.send_pdf(session, payload.report_card_id, payload.phone)
    except WhatsAppNotConnected as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp não está conectado",
        ) from error
    except ReportCardNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Boletim individual não encontrado",
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "WhatsApp não confirmou o envio do boletim; não repita automaticamente"
            ),
        ) from error
    return SendPdfResponse(status="sent")
