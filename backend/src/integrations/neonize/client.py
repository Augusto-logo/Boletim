"""Adaptador Neonize para conexão, pareamento e mensagens."""

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from neonize.aioze.client import ClientFactory, NewAClient
from neonize.aioze.events import ConnectedEv, DisconnectedEv, PairStatusEv
from neonize.exc import IsOnWhatsAppError, PairPhoneError

ConnectionCallback = Callable[[], Awaitable[None]]
PairStatusCallback = Callable[[bool, bool], Awaitable[None]]


class WhatsAppRecipientNotFound(Exception):
    """The WhatsApp lookup did not resolve a registered recipient."""


class NeonizeClient:
    """Possui a sessao Neonize e isola seu ciclo de vida e eventos."""

    def __init__(self, session_path: Path) -> None:
        """Guarda o caminho persistente e prepara o estado interno do cliente."""
        self._session_path = session_path
        self._client: NewAClient | None = None
        self._connection_task: asyncio.Task[None] | None = None
        self._on_connected: ConnectionCallback | None = None
        self._on_disconnected: ConnectionCallback | None = None
        self._on_pair_status: PairStatusCallback | None = None

    async def start(
        self,
        on_connected: ConnectionCallback,
        on_disconnected: ConnectionCallback,
        on_pair_status: PairStatusCallback,
    ) -> None:
        """Registra eventos e inicia a conexão persistente do Neonize."""
        self._on_connected = on_connected
        self._on_disconnected = on_disconnected
        self._on_pair_status = on_pair_status
        self._create_client()
        self._start_connection()

    async def request_pairing_code(self, phone: str) -> str:
        """Solicita o código de vinculação após registrar o cliente Neonize."""
        client = self._client
        if client is None:
            raise RuntimeError("Neonize client must be started before pairing")
        if self._connection_task is None:
            raise RuntimeError("Neonize connection is not running")

        # Aguarda o registro Go em segundo plano antes de chamar PairPhone.
        deadline = asyncio.get_running_loop().time() + 10
        while True:
            try:
                code = await client.PairPhone(phone, show_push_notification=True)
                return str(code)
            except PairPhoneError as error:
                if "client is nil" not in str(error).lower():
                    raise
                if asyncio.get_running_loop().time() >= deadline:
                    raise RuntimeError(
                        "Neonize client did not finish initialization"
                    ) from error
                await asyncio.sleep(0.1)

    async def send_message(self, phone: str, message: str) -> None:
        """Envia texto para número internacional sem o sinal de mais."""
        if self._client is None:
            raise RuntimeError("Neonize client is not initialized")
        await self._client.send_message(phone, message)

    async def resolve_whatsapp_recipient(self, phone: str) -> str | None:
        """Resolve a phone number to the JID returned by WhatsApp, if registered."""
        if self._client is None:
            raise RuntimeError("Neonize client is not initialized")

        try:
            matches = await self._client.is_on_whatsapp(phone)
        except IsOnWhatsAppError:
            return None
        match = next((item for item in matches if item.Query == phone), None)
        if (
            match is None
            or not match.IsIn
            or not match.JID.User
            or not match.JID.Server
        ):
            return None
        return f"{match.JID.User}@{match.JID.Server}"

    async def send_document(
        self,
        phone: str,
        pdf_bytes: bytes,
        filename: str,
        caption: str | None = None,
    ) -> None:
        """Upload and send a PDF document to an international phone number."""
        if self._client is None:
            raise RuntimeError("Neonize client is not initialized")
        recipient = await self.resolve_whatsapp_recipient(phone)
        if recipient is None:
            raise WhatsAppRecipientNotFound
        await self._client.send_document(
            recipient,  # pyright: ignore[reportArgumentType]
            pdf_bytes,
            filename=filename,
            mimetype="application/pdf",
            caption=caption,
        )

    @property
    def is_connected(self) -> bool:
        """Informa se a sessão Neonize está conectada neste momento."""
        return self._client is not None and self._client.is_connected

    async def logout(self) -> None:
        """Invalida as credenciais da conta vinculada antes de removê-la."""
        client = self._client
        if client is None:
            raise RuntimeError("Neonize client is not initialized")
        await client.logout()

    async def delete_session(self) -> None:
        """Fecha o cliente e remove os arquivos locais da sessão Neonize."""
        await self.close()
        prefix = self._session_path.with_suffix("").name
        for path in self._session_path.parent.glob(f"{prefix}.db*"):
            path.unlink(missing_ok=True)

    async def close(self) -> None:
        """Encerra a conexão Neonize e aguarda sua tarefa de longa duração."""
        client = self._client
        if client is None:
            return
        await client.stop()
        task = self._connection_task
        if task is not None:
            try:
                await asyncio.wait_for(task, timeout=5)
            except asyncio.CancelledError:
                pass
            except Exception:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        self._client = None
        self._connection_task = None

    def _create_client(self) -> None:
        """Cria o cliente, suprime QR e instala callbacks sem registrar códigos."""
        if self._client is not None:
            return

        self._session_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._session_path.parent.chmod(0o700)
        # Neonize recebe o prefixo do banco e acrescenta a extensão .db.
        client = NewAClient(str(self._session_path.with_suffix("")))

        async def ignore_pairing_code(
            _client: NewAClient, _code: str, _connected: bool
        ) -> None:
            # Substitui o callback padrão, que registra o código temporário em log.
            return

        async def ignore_qr(_client: NewAClient, _qr: bytes) -> None:
            # O pareamento por QR nao faz parte do contrato deste modulo.
            return

        async def connected(_client: NewAClient, _event: Any) -> None:
            if self._on_connected is not None:
                await self._on_connected()

        async def disconnected(_client: NewAClient, _event: Any) -> None:
            if self._on_disconnected is not None:
                await self._on_disconnected()

        async def pair_status(_client: NewAClient, event: Any) -> None:
            if self._on_pair_status is not None:
                status_field = PairStatusEv.DESCRIPTOR.fields_by_name["Status"]
                status_name = status_field.enum_type.values_by_number[event.Status].name
                await self._on_pair_status(
                    status_name == "SUCCESS",
                    status_name == "ERROR" or bool(event.Error),
                )

        client.paircode(ignore_pairing_code)
        client.qr(ignore_qr)
        client.event(ConnectedEv)(connected)
        client.event(DisconnectedEv)(disconnected)
        client.event(PairStatusEv)(pair_status)
        self._client = client

    def _start_connection(self) -> None:
        """Mantém o loop do Neonize vivo até o encerramento da aplicação."""
        client = self._client
        if client is None:
            raise RuntimeError("Neonize client is not initialized")
        if self._connection_task is None:
            self._connection_task = asyncio.create_task(self._connect_and_idle(client))

    @property
    def account_exists(self) -> bool:
        """Informa se o SQLite Neonize já possui algum dispositivo."""
        database_name = str(self._session_path.with_suffix(""))
        return bool(ClientFactory.get_all_devices_from_db(database_name))

    async def _connect_and_idle(self, client: NewAClient) -> None:
        """Inicia a conexão e aguarda a tarefa interna de longa duração."""
        await client.connect()
        await client.idle()
