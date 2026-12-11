"""Representative full-stack workflows through Nginx and PostgreSQL."""

import json
import os
from io import BytesIO
from pathlib import Path
from typing import Any

import httpx
import pdfplumber
import pytest
from pdf_fixtures import make_synthetic_batch
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

pytestmark = [pytest.mark.integration, pytest.mark.anyio]


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def _upload(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    content: bytes,
    filename: str = "batch.pdf",
) -> httpx.Response:
    return await client.post(
        "/api/v1/report-cards/batches",
        headers=headers,
        files={"file": (filename, content, "application/pdf")},
    )


def _unrecognized_pdf() -> bytes:
    output = BytesIO()
    canvas = Canvas(output)
    canvas.drawString(45, 750, "Documento sem tabela de notas")
    canvas.showPage()
    canvas.save()
    return output.getvalue()


async def test_upload_course_reuse_and_duplicate_conflict(
    client: httpx.AsyncClient, admin_headers: dict[str, str]
) -> None:
    await client.put(
        "/api/v1/report-cards/current-period",
        headers=admin_headers,
        json={"academic_year": 2025, "academic_term": 1},
    )
    result = await _upload(
        client,
        admin_headers,
        make_synthetic_batch([("4,9", "5,9", "6,0")]),
    )
    assert result.status_code == 201, result.text
    assert result.json()["report_count"] == 1
    assert result.json()["course"] == "Curso Sintético"
    assert result.json()["class_name"] == "T1"

    duplicate = await _upload(
        client,
        admin_headers,
        make_synthetic_batch([("4,9", "5,9", "6,0")]),
    )
    assert duplicate.status_code == 409, duplicate.text
    courses_before = await client.get("/api/v1/courses", headers=admin_headers)
    assert sum(item["name"] == "Curso Sintético" for item in courses_before.json()) == 1

    courses = await client.get("/api/v1/courses", headers=admin_headers)
    assert courses.status_code == 200
    assert any(c["name"] == "Curso Sintético" for c in courses.json())


async def test_pdf_download_is_encrypted_and_has_captioned_send(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    user_headers: dict[str, str],
    tmp_path: Path,
) -> None:
    await client.put(
        "/api/v1/report-cards/current-period",
        headers=admin_headers,
        json={"academic_year": 2025, "academic_term": 2},
    )
    created = await _upload(
        client,
        admin_headers,
        make_synthetic_batch(
            [("4,5", "5,9", "6,0")],
            include_second_page=True,
            academic_term=2,
        ).replace(b"T1", b"Z2"),
    )
    assert created.status_code == 201, created.text

    options = await client.get("/api/v1/report-cards/options", headers=user_headers)
    assert options.status_code == 200, options.text
    report_id = options.json()["courses"][0]["classes"][0]["students"][0][
        "report_card_id"
    ]
    pdf_response = await client.get(
        f"/api/v1/report-cards/{report_id}/pdf",
        headers=admin_headers,
        params={
            "course_id": options.json()["courses"][0]["course_id"],
            "class_name": options.json()["courses"][0]["classes"][0]["class_name"],
        },
    )
    assert pdf_response.status_code == 200, pdf_response.text
    protected = tmp_path / "protected.pdf"
    protected.write_bytes(pdf_response.content)
    reader = PdfReader(str(protected))
    assert reader.is_encrypted
    unauthenticated = PdfReader(str(protected))
    assert unauthenticated.is_encrypted
    assert unauthenticated.decrypt("") == 0
    assert reader.decrypt("sje20252") == 1
    assert len(reader.pages) == 2
    assert "Exemplo de Aluno" in (reader.pages[0].extract_text() or "")
    text_content = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "4,5" in text_content
    with pdfplumber.open(protected, password="sje20252") as pdf:
        words = pdf.pages[0].extract_words()
        grade_word = next(word for word in words if word["text"] == "4,5")
        grade_center_x = (grade_word["x0"] + grade_word["x1"]) / 2
        grade_center_y = (grade_word["top"] + grade_word["bottom"]) / 2
        image = (
            pdf.pages[0]
            .crop(
                (
                    grade_center_x - 4,
                    grade_center_y - 4,
                    grade_center_x + 4,
                    grade_center_y + 4,
                )
            )
            .to_image(resolution=72)
        )
        pixel = image.original.getpixel((4, 4))
        assert isinstance(pixel, tuple)
        assert pixel[0] > pixel[2]

    batch_list = await client.get("/api/v1/report-cards/batches", headers=admin_headers)
    assert batch_list.status_code == 200
    assert batch_list.json()[0]["password"] == "sje20252"
    options_json = await client.get(
        "/api/v1/report-cards/options", headers=user_headers
    )
    assert "sje20252" not in options_json.text

    sent = await client.post(
        "/api/v1/whatsapp/send-pdf",
        headers=user_headers,
        json={"report_card_id": report_id, "phone": "5511999999999"},
    )
    assert sent.status_code == 200, sent.text
    await client.delete(
        f"/api/v1/report-cards/batches/{created.json()['batch_id']}",
        headers=admin_headers,
    )
    state_dir = Path(os.getenv("BOLETIM_TEST_STATE_HOST", "/tmp/boletim-test-state"))
    outbox_path = state_dir / "outbox.json"
    assert outbox_path.exists()
    outbox = json.loads(outbox_path.read_text())
    document: Any = outbox["documents"][-1]
    assert document["filename"] == "Exemplo de Aluno.pdf"
    assert document["caption"] == (
        "Olá! 👋 Segue o boletim escolar do aluno *Exemplo de Aluno*. "
        "📄 Para abrir o arquivo, consulte a senha com alguém da secretaria. 🔒"
    )
    assert "sje20252" not in document["caption"]


async def test_atomic_failure_authorization_and_audit_permissions(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    user_headers: dict[str, str],
) -> None:
    await client.put(
        "/api/v1/report-cards/current-period",
        headers=admin_headers,
        json={"academic_year": 2025, "academic_term": 1},
    )
    invalid = await _upload(client, admin_headers, b"not a PDF")
    assert invalid.status_code == 422
    unrecognized = await _upload(client, admin_headers, _unrecognized_pdf())
    assert unrecognized.status_code == 422

    denied_upload = await _upload(
        client, user_headers, make_synthetic_batch([("6,0", "6,0", "6,0")])
    )
    assert denied_upload.status_code == 403

    denied_audit = await client.get("/api/v1/audit-events", headers=user_headers)
    assert denied_audit.status_code == 403

    forbidden_course = await client.post(
        "/api/v1/courses", headers=user_headers, json={"name": "Nope"}
    )
    assert forbidden_course.status_code == 403

    user_courses = await client.get("/api/v1/courses", headers=user_headers)
    assert user_courses.status_code == 200, user_courses.text
    anonymous_courses = await client.get("/api/v1/courses")
    assert anonymous_courses.status_code == 401

    audit = await client.get(
        "/api/v1/audit-events",
        headers=admin_headers,
        params={"page": 1, "page_size": 10, "action": "batch.import"},
    )
    assert audit.status_code == 200, audit.text
    failed_imports = [
        item
        for item in audit.json()["items"]
        if item["action"] == "batch.import" and item["result"] == "failure"
    ]
    assert failed_imports
    assert "5511" not in audit.text


async def test_whatsapp_failure_is_audited_as_uncertain(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    user_headers: dict[str, str],
) -> None:
    await client.put(
        "/api/v1/report-cards/current-period",
        headers=admin_headers,
        json={"academic_year": 2025, "academic_term": 3},
    )
    upload = await _upload(
        client,
        admin_headers,
        make_synthetic_batch([("6,0", "6,0", "6,0")], academic_term=3),
    )
    assert upload.status_code == 201, upload.text
    options = await client.get("/api/v1/report-cards/options", headers=user_headers)
    assert options.status_code == 200
    report_id = options.json()["courses"][0]["classes"][0]["students"][0][
        "report_card_id"
    ]
    outbox_directory = Path(
        os.getenv("BOLETIM_TEST_STATE_HOST", "backend/.integration-state")
    )
    outbox_directory.mkdir(parents=True, exist_ok=True)
    (outbox_directory / "fail-next-document").touch()
    sent = await client.post(
        "/api/v1/whatsapp/send-pdf",
        headers=user_headers,
        json={"report_card_id": report_id, "phone": "5511888888888"},
    )
    assert sent.status_code == 502, sent.text
    assert "não repita automaticamente" in sent.text

    events = await client.get(
        "/api/v1/audit-events",
        headers=admin_headers,
        params={"action": "report_card.send", "result": "uncertain"},
    )
    assert events.status_code == 200
    assert events.json()["total"] >= 1
    assert "5511888888" not in events.text
    await client.delete(
        f"/api/v1/report-cards/batches/{upload.json()['batch_id']}",
        headers=admin_headers,
    )


async def test_audit_filtering_pagination_and_anonymous_access(
    client: httpx.AsyncClient, admin_headers: dict[str, str]
) -> None:
    page = await client.get(
        "/api/v1/audit-events",
        headers=admin_headers,
        params={"page": 1, "page_size": 2, "action": "batch.import"},
    )
    assert page.status_code == 200, page.text
    body = page.json()
    assert body["page"] == 1
    assert len(body["items"]) <= 2
    assert all(item["action"] == "batch.import" for item in body["items"])
    anonymous = await client.get("/api/v1/audit-events")
    assert anonymous.status_code == 401


async def test_manual_send_is_allowed_to_regular_user(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    user_headers: dict[str, str],
) -> None:
    await client.put(
        "/api/v1/report-cards/current-period",
        headers=admin_headers,
        json={"academic_year": 2025, "academic_term": 3},
    )
    uploaded = await _upload(
        client,
        admin_headers,
        make_synthetic_batch([("6,0", "6,0", "6,0")], academic_term=3),
    )
    assert uploaded.status_code == 201, uploaded.text
    choices = await client.get("/api/v1/report-cards/options", headers=user_headers)
    assert choices.status_code == 200
    report_id = choices.json()["courses"][0]["classes"][0]["students"][0][
        "report_card_id"
    ]
    sent = await client.post(
        "/api/v1/whatsapp/send-pdf",
        headers=user_headers,
        json={"report_card_id": report_id, "phone": "5511777777777"},
    )
    assert sent.status_code == 200, sent.text
    await client.delete(
        f"/api/v1/report-cards/batches/{uploaded.json()['batch_id']}",
        headers=admin_headers,
    )


async def test_postgres_audit_events_are_append_only() -> None:
    database_url = os.getenv("TEST_POSTGRES_URL")
    if not database_url:
        pytest.skip("TEST_POSTGRES_URL is not configured")
    engine = create_async_engine(database_url)

    async def assert_immutable() -> None:
        async with engine.connect() as connection:
            event_id = await connection.scalar(
                text(
                    "INSERT INTO audit_events "
                    "(actor_username, action, target_type, target_label, result) "
                    "VALUES ('integration', 'account.create', 'user', 'test', "
                    "'success') RETURNING id"
                )
            )
            await connection.commit()
        for statement in (
            "UPDATE audit_events SET result = 'failure' WHERE id = :event_id",
            "DELETE FROM audit_events WHERE id = :event_id",
        ):
            with pytest.raises(DBAPIError, match="append-only"):
                async with engine.begin() as connection:
                    await connection.execute(text(statement), {"event_id": event_id})

    try:
        await assert_immutable()
    finally:
        await engine.dispose()
