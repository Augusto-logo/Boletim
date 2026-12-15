"""Contratos HTTP da conta institucional do WhatsApp."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from core.phone_numbers import normalize_brazilian_phone

_INVALID_SEND_PHONE_MESSAGE = (
    "Informe um DDD brasileiro válido e um telefone fixo de 8 dígitos iniciado "
    "por 2–5 ou celular de 9 dígitos iniciado por 9."
)


class PairingRequest(BaseModel):
    """Numero E.164 que sera vinculado como remetente institucional."""

    model_config = ConfigDict(str_strip_whitespace=True)

    phone_number: str = Field(
        min_length=9,
        max_length=16,
        pattern=r"^\+[1-9][0-9]{7,14}$",
        description="Numero em formato E.164, incluindo o sinal +.",
    )


class PairingResponse(BaseModel):
    """Codigo temporario retornado somente na requisicao de pareamento."""

    code: str
    status: Literal["pairing"]


class WhatsAppStatusResponse(BaseModel):
    """Estado atual do pareamento ou da conexao WhatsApp."""

    status: Literal["not_configured", "pairing", "connected", "disconnected"]
    phone_number: str | None = None


class WhatsAppPingResponse(BaseModel):
    """Resultado da tentativa de envio da mensagem ping."""

    status: Literal["sent", "disconnected"]
    message: str | None = None


class SendPdfRequest(BaseModel):
    """One report-card PDF and one Brazilian E.164 destination."""

    model_config = ConfigDict(extra="forbid")

    report_card_id: int = Field(gt=0)
    phone: str = Field(min_length=12, max_length=13, pattern=r"^[0-9]+$")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, phone: str) -> str:
        try:
            return normalize_brazilian_phone(phone)[1:]
        except ValueError as error:
            raise ValueError(_INVALID_SEND_PHONE_MESSAGE) from error


class SendPdfResponse(BaseModel):
    """Confirms Neonize accepted one document-send operation."""

    status: Literal["sent"]
