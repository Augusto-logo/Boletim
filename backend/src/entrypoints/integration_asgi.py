"""ASGI entrypoint that replaces the WhatsApp provider with a local fake."""

import json
import os
from collections.abc import Awaitable, Callable
from pathlib import Path

from api.v1 import application as composition
from api.v1.application import create_application
from whatsapp.services import WhatsAppClient


class FakeWhatsAppClient:
    """Deterministic provider double with no network access."""

    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self.is_connected = False
        self.is_logged_in = False
        self.documents: list[dict[str, str | int]] = []
        self.messages: list[dict[str, str]] = []
        self.pairing_requests: list[str] = []
        self.fail_next_document = False
        self.control_file: Path | None = None
        self.outbox_path: Path | None = None

    async def start(
        self,
        on_connected: Callable[[], Awaitable[None]],
        on_disconnected: Callable[[], Awaitable[None]],
        on_pair_status: Callable[[bool, bool], Awaitable[None]],
    ) -> None:
        del on_connected, on_disconnected, on_pair_status
        if self.state_path.exists():
            self.is_logged_in = True
            self.is_connected = True

    async def request_pairing_code(self, phone: str) -> str:
        self.pairing_requests.append(phone)
        self.is_logged_in = True
        self.is_connected = True
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.state_path.write_text("{}")
        except OSError:
            pass
        return "TEST-CODE"

    async def send_message(self, phone: str, message: str) -> None:
        self.messages.append({"phone": phone, "message": message})

    async def send_document(
        self,
        phone: str,
        pdf_bytes: bytes,
        filename: str,
        caption: str | None = None,
    ) -> None:
        control_file = self.control_file
        if control_file is not None and control_file.exists():
            try:
                control_file.unlink()
            except OSError:
                pass
            self.fail_next_document = True
        if self.fail_next_document:
            self.fail_next_document = False
            raise RuntimeError("simulated provider failure")
        self.documents.append(
            {
                "phone": phone,
                "filename": filename,
                "caption": caption or "",
                "size": len(pdf_bytes),
            }
        )
        self._save_state()

    @property
    def account_exists(self) -> bool:
        return self.is_logged_in

    @property
    def is_connected(self) -> bool:
        return self._is_connected

    @is_connected.setter
    def is_connected(self, value: bool) -> None:
        self._is_connected = value

    async def logout(self) -> None:
        self.is_connected = False
        self.is_logged_in = False
        try:
            self.state_path.unlink(missing_ok=True)
        except OSError:
            return

    async def delete_session(self) -> None:
        self.is_connected = False
        self.is_logged_in = False
        try:
            self.state_path.unlink(missing_ok=True)
        except OSError:
            return

    async def close(self) -> None:
        return None

    def _save_state(self) -> None:
        state_path = self.outbox_path or self.state_path
        state_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            state_path.write_text(
                json.dumps(
                    {"documents": self.documents, "messages": self.messages},
                    ensure_ascii=False,
                )
            )
        except OSError:
            # The integration suite must remain usable when its optional outbox
            # mount is not writable; HTTP behavior is still testable.
            return


def create_whatsapp_client(session_dir: Path) -> WhatsAppClient:
    root = Path(os.getenv("WHATSAPP_TEST_STATE_DIR", "/tmp/boletim-test-whatsapp"))
    client = FakeWhatsAppClient(root / "account.json")
    client.control_file = root / "fail-next-document"
    client.outbox_path = root / "outbox.json"
    return client


def create_integration_client(session_dir: Path) -> WhatsAppClient:
    return create_whatsapp_client(session_dir)


composition.create_whatsapp_client = create_integration_client


application = create_application()
