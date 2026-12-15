"""Serviços de aplicação da conta institucional do WhatsApp."""

import asyncio
import json
import re
from collections.abc import Awaitable, Callable
from enum import StrEnum
from pathlib import Path
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from core.phone_numbers import normalize_brazilian_phone
from integrations.neonize.client import WhatsAppRecipientNotFound
from report_cards.schemas import ReportCardPdf
from report_cards.services import get_report_card_pdf

WHATSAPP_SESSION_DIR = Path("/data/whatsapp")
WHATSAPP_CAPTION_MAX_LENGTH = 1024


class WhatsAppClient(Protocol):
    """Define a interface pequena que o serviço requer do cliente Neonize."""

    @property
    def is_connected(self) -> bool:
        """Informa se a conexão está ativa."""

    @property
    def account_exists(self) -> bool:
        """Informa se o armazenamento Neonize já contém uma conta."""

    async def start(
        self,
        on_connected: Callable[[], Awaitable[None]],
        on_disconnected: Callable[[], Awaitable[None]],
        on_pair_status: Callable[[bool, bool], Awaitable[None]],
    ) -> None:
        """Inicia conexão e registra os callbacks de estado."""

    async def request_pairing_code(self, phone: str) -> str:
        """Solicita o código para vincular um telefone."""

    async def send_message(self, phone: str, message: str) -> None:
        """Envia uma mensagem de texto."""

    async def send_document(
        self, phone: str, pdf_bytes: bytes, filename: str, caption: str | None = None
    ) -> None:
        """Envia um documento PDF."""

    async def logout(self) -> None:
        """Invalida as credenciais da conta vinculada."""

    async def delete_session(self) -> None:
        """Fecha o cliente e remove os arquivos locais da sessão."""

    async def close(self) -> None:
        """Encerra a conexão."""


class WhatsAppConnectionState(StrEnum):
    """Estados de pareamento e conexão da conta institucional."""

    NOT_CONFIGURED = "not_configured"
    PAIRING = "pairing"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"


class PairingConflict(Exception):
    """Indica que já existe pareamento pendente ou conta vinculada."""


class WhatsAppNotConnected(Exception):
    """Indica que a operação requer uma conexão ativa."""


class WhatsAppUnlinkFailed(Exception):
    """Indica que não foi possível remover a conta institucional."""


class WhatsAppSendUncertain(Exception):
    """Indica que o cliente não confirmou o envio do documento."""

    def __init__(self, display_name: str | None = None) -> None:
        self.display_name = display_name
        super().__init__("WhatsApp did not confirm the document send")


class WhatsAppRecipientUnavailable(Exception):
    """The recipient is not resolvable as an active WhatsApp account."""


class WhatsAppCaptionTooLong(ValueError):
    """The generated document caption exceeds the provider limit."""


def report_card_caption(display_name: str) -> str:
    """Build the standard caption within the provider's Unicode character limit."""
    caption = (
        f"Olá! 👋 Segue o boletim escolar do aluno *{display_name}*. "
        "📄 Para abrir o arquivo, consulte a senha com alguém da secretaria. 🔒"
    )
    if len(caption.encode("utf-16-le")) // 2 > WHATSAPP_CAPTION_MAX_LENGTH:
        raise WhatsAppCaptionTooLong
    return caption


class WhatsAppService:
    """Coordena o estado da conta e as operações disponibilizadas pelo Neonize."""

    def __init__(
        self,
        client: WhatsAppClient,
        state_path: Path,
        account_exists: bool = False,
    ) -> None:
        """Injeta o adaptador Neonize e o caminho dos metadados persistentes."""
        self._client = client
        self._state_path = state_path
        self._state = WhatsAppConnectionState.NOT_CONFIGURED
        self._phone_number: str | None = None
        self._pending_phone_number: str | None = None
        self._account_exists = account_exists
        self._pairing_deadline: float | None = None
        self._lock = asyncio.Lock()
        self._client_started = False

    @property
    def account_exists(self) -> bool:
        """Informa se o estado local registra uma conta institucional."""
        return self._account_exists

    @account_exists.setter
    def account_exists(self, value: bool) -> None:
        """Atualiza detecção da sessão Neonize antes de iniciar callbacks."""
        self._account_exists = value

    @property
    def client_is_logged_in(self) -> bool:
        """Consulta se o cliente Neonize já tem dispositivo vinculado."""
        return self._client.account_exists

    @property
    def phone_number(self) -> str | None:
        """Expõe o número vinculado ou o número em pareamento."""
        return self._phone_number or self._pending_phone_number

    async def restore(self) -> None:
        """Lê os metadados locais e restaura somente uma sessão vinculada."""
        saved = self._read_saved_state()
        if saved is None:
            if self._client.account_exists:
                self._account_exists = True
                self._state = WhatsAppConnectionState.DISCONNECTED
                await self._start_client()
            return
        self._phone_number = saved
        self._account_exists = True
        self._state = WhatsAppConnectionState.DISCONNECTED
        await self._start_client()
        if self._client.is_connected:
            await self._mark_connected()

    async def request_pairing(self, phone_number: str) -> str:
        """Solicita um codigo temporario e bloqueia tentativas concorrentes."""
        if not re.fullmatch(r"\+[1-9][0-9]{7,14}", phone_number):
            raise ValueError("phone_number must be in E.164 format")
        async with self._lock:
            await self._expire_pairing_if_needed()
            if self._state in {
                WhatsAppConnectionState.PAIRING,
                WhatsAppConnectionState.CONNECTED,
            } or (
                self._phone_number is not None
                or self._pending_phone_number is not None
                or self._account_exists
            ):
                raise PairingConflict
            if self._client.account_exists:
                self._account_exists = True
                raise PairingConflict

            self._state = WhatsAppConnectionState.PAIRING
            self._pending_phone_number = phone_number
            self._pairing_deadline = asyncio.get_running_loop().time() + 150
            was_started = self._client_started
            try:
                await self._start_client()
                if self._client.account_exists:
                    self._account_exists = True
                    raise PairingConflict
                code = await self._client.request_pairing_code(phone_number[1:])
            except PairingConflict:
                if self._account_exists:
                    self._state = WhatsAppConnectionState.DISCONNECTED
                    self._pending_phone_number = None
                    self._pairing_deadline = None
                    if not was_started:
                        await self._stop_client_after_failed_pairing()
                else:
                    await self._clear_account_state()
                raise
            except Exception:
                await self._clear_account_state()
                if not was_started:
                    await self._stop_client_after_failed_pairing()
                raise
            return code

    async def get_status(self) -> WhatsAppConnectionState:
        """Retorna o estado sem enviar mensagens."""
        await self._expire_pairing_if_needed()
        if self._state == WhatsAppConnectionState.NOT_CONFIGURED:
            return self._state
        if (
            self._state == WhatsAppConnectionState.DISCONNECTED
            and self._phone_number is None
            and self._pending_phone_number is not None
        ):
            self._state = WhatsAppConnectionState.PAIRING
            return self._state
        if self._state == WhatsAppConnectionState.PAIRING:
            return self._state
        if (
            self._state == WhatsAppConnectionState.CONNECTED
            and self._client.is_connected
        ):
            await self._mark_connected()
        elif self._state == WhatsAppConnectionState.CONNECTED:
            await self._mark_disconnected()
        elif (
            self._state == WhatsAppConnectionState.DISCONNECTED
            and not self._account_exists
        ):
            self._state = WhatsAppConnectionState.NOT_CONFIGURED
        return self._state

    async def send_ping(self) -> None:
        """Envia exatamente ping para o número da conta institucional."""
        if (
            not self._client.is_connected
            or self._state != WhatsAppConnectionState.CONNECTED
            or self._phone_number is None
        ):
            raise WhatsAppNotConnected
        await self._client.send_message(self._phone_number[1:], "ping")

    async def remove_registration(self) -> None:
        """Desvincula a conta institucional e apaga a sessão local."""
        async with self._lock:
            await self._expire_pairing_if_needed()
            if self._phone_number is None and self._pending_phone_number is not None:
                self._state = WhatsAppConnectionState.NOT_CONFIGURED
                self._pending_phone_number = None
                self._pairing_deadline = None
                try:
                    await self._client.delete_session()
                except Exception as error:
                    raise WhatsAppUnlinkFailed from error
                finally:
                    self._client_started = False
                self._state_path.unlink(missing_ok=True)
                return

            if self._phone_number is None and not self._account_exists:
                try:
                    await self._client.delete_session()
                except Exception as error:
                    raise WhatsAppUnlinkFailed from error
                finally:
                    self._client_started = False
                self._state_path.unlink(missing_ok=True)
                self._state = WhatsAppConnectionState.NOT_CONFIGURED
                return

            try:
                if self._client.is_connected:
                    await self._client.logout()
                await self._client.delete_session()
            except Exception as error:
                raise WhatsAppUnlinkFailed from error
            finally:
                self._client_started = False
            self._phone_number = None
            self._pending_phone_number = None
            self._account_exists = False
            self._state = WhatsAppConnectionState.NOT_CONFIGURED
            self._pairing_deadline = None
            try:
                self._state_path.unlink(missing_ok=True)
            except OSError as error:
                raise WhatsAppUnlinkFailed from error

    async def send_pdf(
        self, session: AsyncSession, report_card_id: int, phone: str
    ) -> ReportCardPdf:
        """Resolve a private PDF and sends it once to one validated destination."""
        if (
            not self._client.is_connected
            or self._state != WhatsAppConnectionState.CONNECTED
        ):
            raise WhatsAppNotConnected
        normalized_phone = normalize_brazilian_phone(phone)
        pdf = await get_report_card_pdf(session, report_card_id)
        caption = report_card_caption(pdf.display_name)
        try:
            await self._client.send_document(
                normalized_phone[1:], pdf.content, pdf.filename, caption
            )
        except WhatsAppRecipientNotFound as error:
            raise WhatsAppRecipientUnavailable from error
        except Exception as error:
            raise WhatsAppSendUncertain(pdf.display_name) from error
        return pdf

    async def close(self) -> None:
        """Encerra a conexão Neonize durante o shutdown da aplicação."""
        if self._client_started:
            await self._client.close()
            self._client_started = False

    async def _start_client(self) -> None:
        """Registra callbacks do módulo e inicia uma única tarefa Neonize."""
        if self._client_started:
            return
        await self._client.start(
            on_connected=self._mark_connected,
            on_disconnected=self._mark_disconnected,
            on_pair_status=self._observe_pair_status,
        )
        self._client_started = True

    async def _stop_client_after_failed_pairing(self) -> None:
        """Fecha uma conexão iniciada só para tentativa de pareamento falha."""
        await self._client.close()
        self._client_started = False

    async def _observe_pair_status(self, successful: bool, failed: bool) -> None:
        """Confirma a vinculação ou libera novo pareamento quando falhar."""
        if failed:
            await self._clear_account_state()
        elif successful:
            if self._pending_phone_number is not None:
                self._phone_number = self._pending_phone_number
                self._pending_phone_number = None
                await self._mark_connected(require_login=False)
            elif self._phone_number is not None:
                await self._mark_connected(require_login=False)

    async def _mark_connected(self, require_login: bool = True) -> None:
        """Persiste o número quando o evento confirma a conta vinculada."""
        if self._phone_number is None:
            return
        if require_login and not self._client.is_connected:
            return
        self._state = WhatsAppConnectionState.CONNECTED
        self._account_exists = True
        self._pending_phone_number = None
        self._pairing_deadline = None
        self._state_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._state_path.parent.chmod(0o700)
        temporary_path = self._state_path.with_suffix(".tmp")
        temporary_path.write_text(json.dumps({"phone_number": self._phone_number}))
        temporary_path.chmod(0o600)
        temporary_path.replace(self._state_path)

    async def _mark_disconnected(self) -> None:
        """Reflete uma queda temporária sem apagar credenciais persistidas."""
        if self._phone_number is not None:
            self._state = WhatsAppConnectionState.DISCONNECTED
            self._account_exists = True
        elif self._pending_phone_number is not None:
            self._state = WhatsAppConnectionState.PAIRING
        elif self._state == WhatsAppConnectionState.PAIRING:
            return

    async def _clear_account_state(self) -> None:
        """Libera nova tentativa após falha ou expiração do pareamento."""
        self._state = WhatsAppConnectionState.NOT_CONFIGURED
        self._phone_number = None
        self._pending_phone_number = None
        self._account_exists = False
        self._pairing_deadline = None
        self._state_path.unlink(missing_ok=True)

    async def _clear_pairing_attempt(self) -> None:
        """Remove apenas o estado temporário de uma tentativa não concluída."""
        self._state = WhatsAppConnectionState.NOT_CONFIGURED
        self._pending_phone_number = None
        self._pairing_deadline = None

    async def _expire_pairing_if_needed(self) -> None:
        """Limpa a tentativa em memória quando o código temporário expira."""
        if (
            self._state == WhatsAppConnectionState.PAIRING
            and self._pairing_deadline is not None
            and asyncio.get_running_loop().time() >= self._pairing_deadline
        ):
            await self._clear_pairing_attempt()
            if self._client_started:
                await self._client.close()
                self._client_started = False

    def _read_saved_state(self) -> str | None:
        """Lê metadados persistidos sem propagar arquivo corrompido ao startup."""
        try:
            data = json.loads(self._state_path.read_text())
            phone_number = data["phone_number"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return phone_number if isinstance(phone_number, str) else None
