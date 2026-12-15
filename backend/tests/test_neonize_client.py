"""Tests for the Neonize WhatsApp adapter."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from neonize.exc import IsOnWhatsAppError

from integrations.neonize.client import NeonizeClient, WhatsAppRecipientNotFound


class FakeNeonizeClient:
    """Captures recipient lookup and document calls without network access."""

    def __init__(self, matches: list[Any]) -> None:
        self.matches = matches
        self.lookups: list[tuple[str, ...]] = []
        self.documents: list[tuple[Any, ...]] = []

    async def is_on_whatsapp(self, *numbers: str) -> list[Any]:
        self.lookups.append(numbers)
        return self.matches

    async def send_document(self, *args: Any, **kwargs: Any) -> None:
        self.documents.append((*args, kwargs))


@pytest.mark.anyio
async def test_send_document_resolves_and_uses_whatsapp_lid(tmp_path: Path) -> None:
    phone = "5533987139363"
    client = FakeNeonizeClient(
        [
            SimpleNamespace(
                Query=phone,
                IsIn=True,
                JID=SimpleNamespace(User="123456789", Server="lid"),
            )
        ]
    )
    adapter = NeonizeClient(tmp_path / "session.db")
    adapter._client = client

    await adapter.send_document(phone, b"pdf", "report.pdf")

    assert client.lookups == [(phone,)]
    assert client.documents[0][0] == "123456789@lid"
    assert client.documents[0][1] == b"pdf"


@pytest.mark.anyio
async def test_send_document_does_not_send_when_lookup_has_no_match(
    tmp_path: Path,
) -> None:
    phone = "5533987139363"
    client = FakeNeonizeClient([])
    adapter = NeonizeClient(tmp_path / "session.db")
    adapter._client = client

    with pytest.raises(WhatsAppRecipientNotFound):
        await adapter.send_document(phone, b"pdf", "report.pdf")

    assert client.lookups == [(phone,)]
    assert client.documents == []


@pytest.mark.anyio
async def test_lookup_error_does_not_send_document(tmp_path: Path) -> None:
    class FailedLookupClient(FakeNeonizeClient):
        async def is_on_whatsapp(self, *numbers: str) -> list[Any]:
            self.lookups.append(numbers)
            raise IsOnWhatsAppError("provider lookup error")

    phone = "5533987139363"
    client = FailedLookupClient([])
    adapter = NeonizeClient(tmp_path / "session.db")
    adapter._client = client

    assert await adapter.resolve_whatsapp_recipient(phone) is None
    assert client.lookups == [(phone,)]
    assert client.documents == []
