"""Testes isolados para a API e os serviços WhatsApp."""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import User
from accounts.security import hash_password
from api.v1.application import create_application
from audit.models import AuditEvent
from core.database import get_session
from courses.models import Course
from report_cards.models import ReportCard, ReportCardBatch
from whatsapp.services import (
    WHATSAPP_CAPTION_MAX_LENGTH,
    PairingConflict,
    WhatsAppCaptionTooLong,
    WhatsAppConnectionState,
    WhatsAppNotConnected,
    WhatsAppRecipientUnavailable,
    WhatsAppService,
    report_card_caption,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    """Executa os testes assíncronos usando o backend asyncio."""
    return "asyncio"


class FakeWhatsAppClient:
    """Simula o adaptador Neonize sem rede ou sessão real."""

    def __init__(self) -> None:
        self.is_connected = False
        self.is_logged_in = False
        self.messages: list[tuple[str, str]] = []
        self.documents: list[tuple[str, bytes, str, str | None]] = []
        self.pairing_requests: list[str] = []
        self.start_calls = 0
        self.logout_calls = 0
        self.session_deleted = False
        self.closed = False
        self.callbacks: dict[str, Any] = {}
        self.code = "AB12CD34"

    async def start(
        self,
        on_connected: Callable[[], Awaitable[None]],
        on_disconnected: Callable[[], Awaitable[None]],
        on_pair_status: Callable[[bool, bool], Awaitable[None]],
    ) -> None:
        """Guarda callbacks e conta inicializações do fake."""
        self.callbacks = {
            "on_connected": on_connected,
            "on_disconnected": on_disconnected,
            "on_pair_status": on_pair_status,
        }
        self.start_calls += 1

    async def request_pairing_code(self, phone: str) -> str:
        """Retorna código fixo e registra o telefone solicitado."""
        self.pairing_requests.append(phone)
        return self.code

    async def send_message(self, phone: str, message: str) -> None:
        """Armazena mensagens enviadas para permitir asserções."""
        self.messages.append((phone, message))

    async def send_document(
        self,
        phone: str,
        pdf_bytes: bytes,
        filename: str,
        caption: str | None = None,
    ) -> None:
        """Armazena documentos para testar envio sem chamar WhatsApp real."""
        self.documents.append((phone, pdf_bytes, filename, caption))

    @property
    def account_exists(self) -> bool:
        """Indica se a sessão simulada já possui conta."""
        return self.is_logged_in

    async def logout(self) -> None:
        """Registra o logout e invalida a conta simulada."""
        self.logout_calls += 1
        self.is_connected = False
        self.is_logged_in = False

    async def delete_session(self) -> None:
        """Registra a remoção da sessão simulada."""
        self.session_deleted = True
        await self.close()

    async def close(self) -> None:
        """Registra o encerramento do fake."""
        self.closed = True


async def test_service_pairing_conflict_and_ping_persist_state(tmp_path: Path) -> None:
    """Confirma bloqueio de nova tentativa e ping após vínculo confirmado."""
    client = FakeWhatsAppClient()
    service = WhatsAppService(client, tmp_path / "account.json")

    code = await service.request_pairing("+14155552671")
    assert code == "AB12CD34"
    assert await service.get_status() == WhatsAppConnectionState.PAIRING
    with pytest.raises(PairingConflict):
        await service.request_pairing("+14155552672")

    client.is_logged_in = True
    client.is_connected = True
    service._phone_number = "+14155552671"
    await client.callbacks["on_pair_status"](True, False)
    assert await service.get_status() == WhatsAppConnectionState.CONNECTED
    assert json.loads((tmp_path / "account.json").read_text()) == {
        "phone_number": "+14155552671"
    }

    await service.send_ping()
    assert client.messages == [("14155552671", "ping")]


def test_report_card_caption_preserves_accents_spaces_and_duplicate_suffix() -> None:
    caption = report_card_caption("José da Silva (1)")
    assert caption == (
        "Olá! 👋 Segue o boletim escolar do aluno *José da Silva (1)*. "
        "📄 Para abrir o arquivo, consulte a senha com alguém da secretaria. 🔒"
    )
    assert len(caption.encode("utf-16-le")) // 2 <= WHATSAPP_CAPTION_MAX_LENGTH


def test_report_card_caption_validates_limit_without_truncating_name() -> None:
    fixed_text = report_card_caption("")
    exact_name_length = 1024 - len(fixed_text.encode("utf-16-le")) // 2
    accepted_name = "x" * exact_name_length
    assert len(report_card_caption(accepted_name).encode("utf-16-le")) // 2 == 1024

    with pytest.raises(WhatsAppCaptionTooLong):
        report_card_caption(f"{accepted_name}x")

    emoji_name = "😀" * ((1024 - 115) // 2)
    emoji_caption = report_card_caption(emoji_name)
    assert len(emoji_caption.encode("utf-16-le")) // 2 <= 1024
    with pytest.raises(WhatsAppCaptionTooLong):
        report_card_caption(emoji_name + "😀😀")


async def test_failed_and_expired_pairing_can_be_retried(tmp_path: Path) -> None:
    """Libera nova tentativa em falha de vínculo e expiração do código."""
    client = FakeWhatsAppClient()
    service = WhatsAppService(client, tmp_path / "account.json")

    await service.request_pairing("+14155552671")
    await client.callbacks["on_pair_status"](False, True)
    assert await service.get_status() == WhatsAppConnectionState.NOT_CONFIGURED
    await service.request_pairing("+14155552672")

    service._pairing_deadline = asyncio.get_running_loop().time() - 1
    assert await service.get_status() == WhatsAppConnectionState.NOT_CONFIGURED
    await service.request_pairing("+14155552673")
    assert client.pairing_requests == ["14155552671", "14155552672", "14155552673"]


async def test_ping_when_disconnected_does_not_send(tmp_path: Path) -> None:
    """Não envia nada quando não há cliente conectado e conta vinculada."""
    client = FakeWhatsAppClient()
    service = WhatsAppService(client, tmp_path / "account.json")

    with pytest.raises(WhatsAppNotConnected):
        await service.send_ping()

    assert client.messages == []


async def test_remove_registration_logs_out_and_clears_local_state(
    tmp_path: Path,
) -> None:
    """Desvincula a conta conectada e apaga metadados e sessão locais."""
    client = FakeWhatsAppClient()
    state_path = tmp_path / "account.json"
    state_path.write_text(json.dumps({"phone_number": "+14155552671"}))
    service = WhatsAppService(client, state_path)
    client.is_logged_in = True
    client.is_connected = True
    service._phone_number = "+14155552671"
    service._account_exists = True
    service._state = WhatsAppConnectionState.CONNECTED

    await service.remove_registration()

    assert client.logout_calls == 1
    assert client.session_deleted is True
    assert state_path.exists() is False
    assert service.phone_number is None
    assert await service.get_status() == WhatsAppConnectionState.NOT_CONFIGURED


async def test_remove_registration_cancels_pending_pairing(tmp_path: Path) -> None:
    """Cancela uma tentativa pendente sem exigir logout."""
    client = FakeWhatsAppClient()
    state_path = tmp_path / "account.json"
    service = WhatsAppService(client, state_path)

    await service.request_pairing("+14155552671")
    await service.remove_registration()

    assert client.logout_calls == 0
    assert client.session_deleted is True
    assert service.phone_number is None
    assert await service.get_status() == WhatsAppConnectionState.NOT_CONFIGURED


async def test_restore_reconnects_and_refuses_repairing_existing_account(
    tmp_path: Path,
) -> None:
    """Restaura telefone vinculado e bloqueia pareamento para sessão existente."""
    state_path = tmp_path / "account.json"
    state_path.write_text(json.dumps({"phone_number": "+14155552671"}))
    client = FakeWhatsAppClient()
    service = WhatsAppService(client, state_path)

    await service.restore()
    assert client.start_calls == 1
    assert await service.get_status() == WhatsAppConnectionState.DISCONNECTED
    with pytest.raises(PairingConflict):
        await service.request_pairing("+14155552672")


async def test_whatsapp_routes_are_super_user_only_and_use_fake(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Testa autenticação, status, pareamento e ping nos endpoints FastAPI."""
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        session.add_all(
            [
                User(
                    username="admin",
                    password_hash=hash_password("admin-password"),
                    is_super_user=True,
                ),
                User(
                    username="servidor",
                    password_hash=hash_password("user-password"),
                    is_first_password_changed=True,
                ),
                Course(id=1, name="Curso", normalized_name="curso"),
                ReportCardBatch(
                    id=1,
                    course_id=1,
                    class_name="Turma",
                    academic_year=2026,
                    academic_term=1,
                ),
                ReportCard(
                    id=1,
                    batch_id=1,
                    student_name="Aluno",
                    display_name="Aluno",
                    storage_key="1.pdf",
                ),
            ]
        )
        await session.commit()

    storage_dir = tmp_path / "report-cards"
    storage_dir.mkdir(parents=True)
    (storage_dir / "1.pdf").write_bytes(b"%PDF-test")
    monkeypatch.setattr("report_cards.services.get_storage_dir", lambda: storage_dir)

    application = create_application()
    fake_client = FakeWhatsAppClient()
    service = WhatsAppService(fake_client, tmp_path / "account.json")
    application.state.whatsapp_service = service

    async def override_session() -> AsyncIterator[AsyncSession]:
        """Injeta o banco SQLite temporário na autenticação da API."""
        async with session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = override_session
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application), base_url="http://test"
    ) as client:
        admin_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "admin", "password": "admin-password"},
        )
        user_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "servidor", "password": "user-password"},
        )
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }
        user_headers = {"Authorization": f"Bearer {user_login.json()['access_token']}"}

        unauthorized = await client.get("/api/v1/whatsapp/status")
        denied = await client.post(
            "/api/v1/whatsapp/pairing",
            json={"phone_number": "+14155552671"},
            headers=user_headers,
        )
        denied_delete = await client.delete(
            "/api/v1/whatsapp/registration", headers=user_headers
        )
        denied_status = await client.get(
            "/api/v1/whatsapp/status", headers=user_headers
        )
        denied_ping = await client.post("/api/v1/whatsapp/ping", headers=user_headers)
        assert unauthorized.status_code == 401
        assert denied.status_code == 403
        assert denied_delete.status_code == 403
        assert denied_status.status_code == 403
        assert denied_ping.status_code == 403

        invalid_phone = await client.post(
            "/api/v1/whatsapp/pairing",
            json={"phone_number": "14155552671"},
            headers=admin_headers,
        )
        assert invalid_phone.status_code == 422

        initial_status = await client.get(
            "/api/v1/whatsapp/status", headers=admin_headers
        )
        assert initial_status.json() == {
            "status": "not_configured",
            "phone_number": None,
        }

        disconnected_ping = await client.post(
            "/api/v1/whatsapp/ping", headers=admin_headers
        )
        assert disconnected_ping.status_code == 503
        assert fake_client.messages == []

        pairing = await client.post(
            "/api/v1/whatsapp/pairing",
            json={"phone_number": "+14155552671"},
            headers=admin_headers,
        )
        assert pairing.status_code == 200
        assert pairing.json() == {"code": "AB12CD34", "status": "pairing"}
        assert "AB12CD34" not in caplog.text

        pending_status = await client.get(
            "/api/v1/whatsapp/status", headers=admin_headers
        )
        assert pending_status.json() == {
            "status": "pairing",
            "phone_number": "+14155552671",
        }

        conflict = await client.post(
            "/api/v1/whatsapp/pairing",
            json={"phone_number": "+14155552672"},
            headers=admin_headers,
        )
        assert conflict.status_code == 409

        fake_client.is_connected = True
        fake_client.is_logged_in = True
        await fake_client.callbacks["on_pair_status"](True, False)
        connected_ping = await client.post(
            "/api/v1/whatsapp/ping", headers=admin_headers
        )
        assert connected_ping.status_code == 200
        assert connected_ping.json() == {"status": "sent", "message": "ping"}
        assert fake_client.messages == [("14155552671", "ping")]

        connected_status = await client.get(
            "/api/v1/whatsapp/status", headers=admin_headers
        )
        assert connected_status.json() == {
            "status": "connected",
            "phone_number": "+14155552671",
        }

        user_send = await client.post(
            "/api/v1/whatsapp/send-pdf",
            json={"report_card_id": 1, "phone": "5511999999999"},
            headers=user_headers,
        )
        assert user_send.status_code == 200
        assert fake_client.documents[-1][3] is not None
        assert "SJE20261" not in fake_client.documents[-1][3]
        assert fake_client.documents[-1:] == [
            (
                "5511999999999",
                b"%PDF-test",
                "Aluno.pdf",
                (
                    "Olá! 👋 Segue o boletim escolar do aluno *Aluno*. "
                    "📄 Para abrir o arquivo, consulte a senha com alguém da "
                    "secretaria. 🔒"
                ),
            )
        ]

        user_cannot_manage_whatsapp = await client.post(
            "/api/v1/whatsapp/ping", headers=user_headers
        )
        assert user_cannot_manage_whatsapp.status_code == 403

        invalid_send = await client.post(
            "/api/v1/whatsapp/send-pdf",
            json={"report_card_id": 1, "phone": "+5511999999999"},
            headers=admin_headers,
        )
        assert invalid_send.status_code == 422
        assert invalid_send.json()["errors"] == [
            {
                "field": "phone",
                "message": (
                    "Telefone inválido. Informe um DDD brasileiro válido e um "
                    "telefone fixo de 8 dígitos iniciado por 2–5 ou celular de "
                    "9 dígitos iniciado por 9."
                ),
            }
        ]

        sent_pdf = await client.post(
            "/api/v1/whatsapp/send-pdf",
            json={"report_card_id": 1, "phone": "5511999999999"},
            headers=user_headers,
        )
        assert sent_pdf.status_code == 200
        assert sent_pdf.json() == {"status": "sent"}
        assert fake_client.documents[-1][3] is not None
        assert "SJE20261" not in fake_client.documents[-1][3]
        assert fake_client.documents[-1:] == [
            (
                "5511999999999",
                b"%PDF-test",
                "Aluno.pdf",
                (
                    "Olá! 👋 Segue o boletim escolar do aluno *Aluno*. "
                    "📄 Para abrir o arquivo, consulte a senha com alguém da "
                    "secretaria. 🔒"
                ),
            )
        ]

        async def unresolved_service_send(*_args: Any, **_kwargs: Any) -> Any:
            raise WhatsAppRecipientUnavailable

        before_unresolved_send = len(fake_client.documents)
        with monkeypatch.context() as patcher:
            patcher.setattr(
                "whatsapp.endpoints.WhatsAppService.send_pdf",
                unresolved_service_send,
            )
            unresolved_send = await client.post(
                "/api/v1/whatsapp/send-pdf",
                json={"report_card_id": 1, "phone": "5533999999999"},
                headers=admin_headers,
            )
        assert unresolved_send.status_code == 422
        assert unresolved_send.json()["detail"] == (
            "Este número não foi localizado no WhatsApp. "
            "Confira o DDD e o número do destinatário."
        )
        assert len(fake_client.documents) == before_unresolved_send

        missing_pdf = await client.post(
            "/api/v1/whatsapp/send-pdf",
            json={"report_card_id": 99, "phone": "5511999999999"},
            headers=admin_headers,
        )
        assert missing_pdf.status_code == 404

        async def fail_document_send(
            _phone: str,
            _pdf_bytes: bytes,
            _filename: str,
            _caption: str | None = None,
        ) -> None:
            raise RuntimeError("provider timeout")

        original_send_document = fake_client.send_document
        with monkeypatch.context() as patcher:
            patcher.setattr(fake_client, "send_document", fail_document_send)
            uncertain_send = await client.post(
                "/api/v1/whatsapp/send-pdf",
                json={"report_card_id": 1, "phone": "5511999999999"},
                headers=admin_headers,
            )
        assert fake_client.send_document == original_send_document
        assert uncertain_send.status_code == 502
        assert uncertain_send.json()["title"] == "Falha em serviço externo"

        async def fail_audit_recording(*_args: Any, **_kwargs: Any) -> None:
            raise RuntimeError("audit store unavailable")

        with monkeypatch.context() as patcher:
            patcher.setattr("audit.services.record_event", fail_audit_recording)
            accepted_with_audit_failure = await client.post(
                "/api/v1/whatsapp/send-pdf",
                json={"report_card_id": 1, "phone": "5511999999999"},
                headers=admin_headers,
            )
        assert accepted_with_audit_failure.status_code == 200
        assert fake_client.documents[-1:] == [
            (
                "5511999999999",
                b"%PDF-test",
                "Aluno.pdf",
                (
                    "Olá! 👋 Segue o boletim escolar do aluno *Aluno*. "
                    "📄 Para abrir o arquivo, consulte a senha com alguém da "
                    "secretaria. 🔒"
                ),
            )
        ]

        overlong_display_name = "Aluno " + "x" * 1018
        async with session_factory() as session:
            report = await session.get(ReportCard, 1)
            assert report is not None
            report.display_name = overlong_display_name
            await session.commit()
        before_long_name_send = len(fake_client.documents)
        long_name_send = await client.post(
            "/api/v1/whatsapp/send-pdf",
            json={"report_card_id": 1, "phone": "5511999999999"},
            headers=admin_headers,
        )
        assert long_name_send.status_code == 422
        assert long_name_send.json()["errors"] == [
            {
                "field": "report_card_id",
                "message": "O nome do aluno é longo demais para a legenda do WhatsApp.",
            }
        ]
        assert len(fake_client.documents) == before_long_name_send

        removed = await client.delete(
            "/api/v1/whatsapp/registration", headers=admin_headers
        )
        assert removed.status_code == 204
        assert fake_client.logout_calls == 1
        assert fake_client.session_deleted is True
        assert (tmp_path / "account.json").exists() is False
        removed_status = await client.get(
            "/api/v1/whatsapp/status", headers=admin_headers
        )
        assert removed_status.json() == {
            "status": "not_configured",
            "phone_number": None,
        }

        async with session_factory() as session:
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
        actions = [event.action for event in events]
        assert actions.count("whatsapp.pairing") == 2
        assert actions.count("whatsapp.test") == 2
        assert actions.count("whatsapp.remove") == 1
        assert actions.count("report_card.send") == 5
        send_events = [event for event in events if event.action == "report_card.send"]
        assert [event.result for event in send_events] == [
            "success",
            "success",
            "failure",
            "failure",
            "uncertain",
        ]
        assert [event.event_metadata["phone"] for event in send_events] == [
            "5511*****9999",
            "5511*****9999",
            "5533*****9999",
            "5511*****9999",
            "5511*****9999",
        ]
        assert [event.target_label for event in send_events] == [
            "Aluno",
            "Aluno",
            "Boletim 1",
            "Boletim 99",
            "Aluno",
        ]
        assert send_events[0].actor_username == "servidor"
        assert all(
            event.actor_username == "admin"
            for event in events
            if event.action != "report_card.send"
        )
        assert "5511999999999" not in json.dumps(
            [event.event_metadata for event in events]
        )

    await engine.dispose()
