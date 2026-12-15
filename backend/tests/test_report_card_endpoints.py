from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlmodel import SQLModel

from accounts.models import User
from accounts.security import hash_password
from api.v1.application import create_application
from audit.models import AuditEvent
from core.database import get_session
from courses.models import Course
from report_cards.models import ReportCard, ReportCardBatch
from report_cards.services import (
    PdfProcessingError,
    _remove_report_card_file,
)

pytestmark = pytest.mark.anyio
EXAMPLES_DIR = Path(__file__).parents[2] / "examples"
LOT_PDF = EXAMPLES_DIR / "lote1.pdf"

requires_lote_pdf = pytest.mark.requires_lote_pdf
requires_lote2_pdf = pytest.mark.requires_lote2_pdf


@requires_lote2_pdf
async def test_multi_class_upload_is_atomic_and_returns_each_batch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    client, session_factory, engine, admin_headers = await _prepare_application(
        monkeypatch, tmp_path
    )
    try:
        response = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "multi-class.pdf",
                    (EXAMPLES_DIR / "lote2.pdf").read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert response.status_code == 201
        batches = response.json()["batches"]
        assert {batch["class_name"]: batch["report_count"] for batch in batches} == {
            "I1SJITNDI1": 35,
            "I1SJITNDI2": 35,
            "I2SJITNDI1": 35,
            "I2SJITNDI2": 33,
            "I3SJITNDI1": 35,
            "I3SJITNDI2": 32,
        }
        assert sum(batch["report_count"] for batch in batches) == 205

        async with session_factory() as session:
            persisted_batches = list(await session.scalars(select(ReportCardBatch)))
            persisted_cards = list(await session.scalars(select(ReportCard)))
            events = list(await session.scalars(select(AuditEvent)))
        assert len(persisted_batches) == 6
        assert len(persisted_cards) == 205
        assert sum(event.action == "batch.import" for event in events) == 6

        duplicate = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "multi-class.pdf",
                    (EXAMPLES_DIR / "lote2.pdf").read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert duplicate.status_code == 409
        async with session_factory() as session:
            persisted_batches_after_duplicate = list(
                await session.scalars(select(ReportCardBatch))
            )
            duplicate_batch_count = len(persisted_batches_after_duplicate)
            assert len(list(await session.scalars(select(ReportCard)))) == 205
        assert duplicate_batch_count == 6

        async with session_factory() as session:
            course = await session.scalar(select(Course))
            assert course is not None and course.id is not None
            session.add(
                ReportCardBatch(
                    course_id=course.id,
                    class_name="I1SJITNDI1",
                    academic_year=2025,
                    academic_term=2,
                )
            )
            await session.commit()

        partial_duplicate = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "multi-class.pdf",
                    (EXAMPLES_DIR / "lote2.pdf").read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert partial_duplicate.status_code == 409
        async with session_factory() as session:
            persisted_batches = list(await session.scalars(select(ReportCardBatch)))
            persisted_cards = list(await session.scalars(select(ReportCard)))
        assert len(persisted_batches) == 7
        assert len(persisted_cards) == 205
    finally:
        await client.aclose()
        await engine.dispose()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@requires_lote_pdf
async def test_report_card_routes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    batch_pdf = LOT_PDF.read_bytes()
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    storage_dir = tmp_path / "report-card-files"
    monkeypatch.setattr("report_cards.services.get_storage_dir", lambda: storage_dir)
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
            ]
        )
        await session.commit()

    application = create_application()

    async def override_session() -> AsyncIterator[AsyncSession]:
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

        created = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.pdf", batch_pdf, "application/pdf")},
            headers=admin_headers,
        )
        assert created.status_code == 201
        assert created.json() == {
            "batches": [
                {
                    "batch_id": 1,
                    "course": "Agrimensura",
                    "class_name": "I1SJITAGM1",
                    "academic_year": 2025,
                    "academic_term": 1,
                    "report_count": 41,
                }
            ]
        }

        courses = await client.get("/api/v1/courses", headers=admin_headers)
        assert [course["name"] for course in courses.json()] == ["Agrimensura"]
        course_id = courses.json()[0]["id"]

        unset_period = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1",
            headers=user_headers,
        )
        assert unset_period.status_code == 409

        unset_options = await client.get(
            "/api/v1/report-cards/options", headers=user_headers
        )
        assert unset_options.status_code == 409
        assert unset_options.json()["detail"] == (
            "O período letivo atual não está configurado."
        )

        user_cannot_set_period = await client.put(
            "/api/v1/report-cards/current-period",
            json={"academic_year": 2025, "academic_term": 1},
            headers=user_headers,
        )
        assert user_cannot_set_period.status_code == 403

        set_period = await client.put(
            "/api/v1/report-cards/current-period",
            json={"academic_year": 2025, "academic_term": 1},
            headers=admin_headers,
        )
        assert set_period.status_code == 200
        assert set_period.json() == {"academic_year": 2025, "academic_term": 1}

        get_period = await client.get(
            "/api/v1/report-cards/current-period", headers=user_headers
        )
        assert get_period.status_code == 200

        upload_as_user = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.pdf", batch_pdf, "application/pdf")},
            headers=user_headers,
        )
        assert upload_as_user.status_code == 403

        for headers in (admin_headers, user_headers):
            options = await client.get("/api/v1/report-cards/options", headers=headers)
            assert options.status_code == 200
            payload = options.json()
            assert payload["academic_year"] == 2025
            assert payload["academic_term"] == 1
            assert len(payload["courses"]) == 1
            course = payload["courses"][0]
            assert course["course_id"] == course_id
            assert course["course_name"] == "Agrimensura"
            assert len(course["classes"]) == 1
            class_option = course["classes"][0]
            assert class_option["class_name"] == "I1SJITAGM1"
            assert len(class_option["students"]) == 41
            assert sorted(
                student["report_card_id"] for student in class_option["students"]
            ) == list(range(1, 42))
            assert all(student["student_name"] for student in class_option["students"])
        async with session_factory() as session:
            session.add(
                ReportCardBatch(
                    course_id=course_id,
                    class_name="I2SJITAGM1",
                    academic_year=2024,
                    academic_term=3,
                )
            )
            await session.commit()

        batches = await client.get(
            "/api/v1/report-cards/batches", headers=admin_headers
        )
        assert batches.status_code == 200
        assert batches.json() == [
            {
                "batch_id": 1,
                "course": "Agrimensura",
                "class_name": "I1SJITAGM1",
                "academic_year": 2025,
                "academic_term": 1,
                "report_count": 41,
                "password": "sje20251",
            },
            {
                "batch_id": 2,
                "course": "Agrimensura",
                "class_name": "I2SJITAGM1",
                "academic_year": 2024,
                "academic_term": 3,
                "report_count": 0,
                "password": "sje20243",
            },
        ]

        batches_as_user = await client.get(
            "/api/v1/report-cards/batches", headers=user_headers
        )
        assert batches_as_user.status_code == 403

        user_cannot_delete_batch = await client.delete(
            "/api/v1/report-cards/batches/1", headers=user_headers
        )
        assert user_cannot_delete_batch.status_code == 403

        unauthenticated_options = await client.get("/api/v1/report-cards/options")
        unauthenticated_period = await client.get("/api/v1/report-cards/current-period")
        unauthenticated_cards = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1",
        )
        user_period = await client.get(
            "/api/v1/report-cards/current-period", headers=user_headers
        )
        assert unauthenticated_options.status_code == 401
        assert unauthenticated_period.status_code == 401
        assert unauthenticated_cards.status_code == 401
        assert user_period.status_code == 200

        listed_by_user = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1",
            headers=user_headers,
        )
        assert listed_by_user.status_code == 200
        assert len(listed_by_user.json()) == 41
        assert listed_by_user.json()[0]["student_name"]
        assert isinstance(listed_by_user.json()[0]["report_card_id"], int)
        assert "storage_key" not in listed_by_user.json()[0]

        partial_period = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1&academic_year=2025",
            headers=user_headers,
        )
        assert partial_period.status_code == 422

        explicit_period = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1&academic_year=2025&academic_term=1",
            headers=user_headers,
        )
        assert explicit_period.status_code == 200

        invalid_term = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1&academic_year=2025&academic_term=4",
            headers=user_headers,
        )
        assert invalid_term.status_code == 422

        too_large = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "large.pdf",
                    b"%PDF-" + b"0" * (20 * 1024 * 1024),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert too_large.status_code == 413

        unsupported_content_type = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.txt", b"text", "text/plain")},
            headers=admin_headers,
        )
        assert unsupported_content_type.status_code == 415

        duplicate = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.pdf", batch_pdf, "application/pdf")},
            headers=admin_headers,
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["detail"] == "Este lote já foi enviado."

        invalid_file = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("not.pdf", b"not a pdf", "application/pdf")},
            headers=admin_headers,
        )
        assert invalid_file.status_code == 422

        delete_as_user = await client.delete(
            "/api/v1/report-cards/batches/1", headers=user_headers
        )
        assert delete_as_user.status_code == 403

        def fail_one_file(path: Path) -> None:
            if path.name == "1.pdf":
                raise PermissionError("file is locked")
            _remove_report_card_file(path)

        with monkeypatch.context() as patcher:
            patcher.setattr(
                "report_cards.services._remove_report_card_file", fail_one_file
            )
            partial_delete = await client.delete(
                "/api/v1/report-cards/batches/1", headers=admin_headers
            )

        assert partial_delete.status_code == 200
        assert partial_delete.json() == {
            "batch_id": 1,
            "course": "Agrimensura",
            "class_name": "I1SJITAGM1",
            "academic_year": 2025,
            "academic_term": 1,
            "deleted": False,
            "initial_report_card_count": 41,
            "deleted_report_card_count": 40,
            "deleted_file_count": 40,
            "missing_file_count": 0,
            "remaining_report_card_count": 1,
            "errors": ["Report card 1: unable to remove PDF (file is locked)"],
            "error_count": 1,
        }
        remaining_batches = await client.get(
            "/api/v1/report-cards/batches", headers=admin_headers
        )
        assert remaining_batches.json()[0]["report_count"] == 1

        retry_delete = await client.delete(
            "/api/v1/report-cards/batches/1", headers=admin_headers
        )
        assert retry_delete.status_code == 200
        assert retry_delete.json()["deleted"] is True
        assert retry_delete.json()["deleted_report_card_count"] == 1

        delete_empty_batch = await client.delete(
            "/api/v1/report-cards/batches/2", headers=admin_headers
        )
        assert delete_empty_batch.status_code == 200
        assert delete_empty_batch.json()["deleted"] is True
        assert delete_empty_batch.json()["initial_report_card_count"] == 0

        missing_batch = await client.delete(
            "/api/v1/report-cards/batches/2", headers=admin_headers
        )
        assert missing_batch.status_code == 404

        # Authorization is flat: every authenticated account sees every course.
        other_course = await client.post(
            "/api/v1/courses", json={"name": "Edificações"}, headers=admin_headers
        )
        assert other_course.status_code == 201
        async with session_factory() as session:
            batch = ReportCardBatch(
                course_id=other_course.json()["id"],
                class_name="2A",
                academic_year=2025,
                academic_term=1,
            )
            session.add(batch)
            await session.flush()
            assert batch.id is not None
            session.add(
                ReportCard(
                    batch_id=batch.id,
                    student_name="Aluna de outro curso",
                    display_name="Aluna de outro curso",
                    storage_key="other-course.pdf",
                )
            )
            await session.commit()

        admin_options = await client.get(
            "/api/v1/report-cards/options", headers=admin_headers
        )
        user_options = await client.get(
            "/api/v1/report-cards/options", headers=user_headers
        )
        assert admin_options.json() == user_options.json()
        assert [course["course_name"] for course in user_options.json()["courses"]] == [
            "Edificações"
        ]
        other_course_cards = await client.get(
            f"/api/v1/report-cards?course_id={other_course.json()['id']}&class_name=2A",
            headers=user_headers,
        )
        assert other_course_cards.status_code == 200
        assert [card["student_name"] for card in other_course_cards.json()] == [
            "Aluna de outro curso"
        ]

        async with session_factory() as session:
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
        actions = [event.action for event in events]
        assert actions.count("batch.import") == 5
        assert (
            sum(
                1
                for event in events
                if event.action == "batch.import" and event.result == "success"
            )
            == 1
        )
        assert actions.count("course.create") == 2
        auto_course_event = next(
            event
            for event in events
            if event.action == "course.create"
            and event.event_metadata.get("origin") == "batch_import"
        )
        assert auto_course_event.target_label == "Agrimensura"
        assert auto_course_event.target_id == str(course_id)
        assert actions.count("academic_period.update") == 1
        assert all(event.actor_username == "admin" for event in events)
        assert "storage_key" not in {
            key for event in events for key in event.event_metadata
        }

    await engine.dispose()


async def _prepare_application(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> tuple[
    httpx.AsyncClient,
    async_sessionmaker[AsyncSession],
    AsyncEngine,
    dict[str, str],
]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    storage_dir = tmp_path / "report-card-files"
    monkeypatch.setattr("report_cards.services.get_storage_dir", lambda: storage_dir)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def enable_explicit_sqlite_transactions(
        dbapi_connection: object, _record: object
    ) -> None:
        dbapi_connection.isolation_level = None  # type: ignore[attr-defined]

    @event.listens_for(engine.sync_engine, "begin")
    def begin_sqlite_transaction(connection: object) -> None:
        connection.exec_driver_sql("BEGIN")  # type: ignore[attr-defined]

    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        session.add(
            User(
                username="admin",
                password_hash=hash_password("admin-password"),
                is_super_user=True,
            )
        )
        await session.commit()

    application = create_application()

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = override_session
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application), base_url="http://test"
    )
    login = await client.post(
        "/api/v1/auth/token",
        data={"username": "admin", "password": "admin-password"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return client, session_factory, engine, headers


@requires_lote_pdf
async def test_first_upload_creates_course_and_reuses_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    client, session_factory, engine, admin_headers = await _prepare_application(
        monkeypatch, tmp_path
    )
    try:
        first = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "batch.pdf",
                    LOT_PDF.read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert first.status_code == 201
        assert first.json()["batches"][0]["course"] == "Agrimensura"
        assert len(first.json()["batches"]) == 1

        # The second call intentionally repeats the real batch to exercise course
        # reuse before duplicate-batch validation rejects it.
        second = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "batch.pdf",
                    LOT_PDF.read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert second.status_code == 409
        assert second.json()["detail"] == "Este lote já foi enviado."

        invalid_upload = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("invalid.pdf", b"not a pdf", "application/pdf")},
            headers=admin_headers,
        )
        assert invalid_upload.status_code == 422

        courses = await client.get("/api/v1/courses", headers=admin_headers)
        assert courses.status_code == 200
        assert len(courses.json()) == 1
        course_id = courses.json()[0]["id"]
        async with session_factory() as session:
            assert len(list(await session.scalars(select(Course)))) == 1
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
        assert course_id is not None

        auto_events = [
            event
            for event in events
            if event.action == "course.create"
            and event.event_metadata.get("origin") == "batch_import"
        ]
        assert len(auto_events) == 1
        assert auto_events[0].target_id == str(course_id)
        assert auto_events[0].target_label == "Agrimensura"
        assert (
            sum(
                event.action == "batch.import"
                and event.result == "failure"
                and event.event_metadata.get("reason") == "duplicate_batch"
                for event in events
            )
            == 1
        )
        assert (
            sum(
                event.action == "batch.import"
                and event.result == "failure"
                and event.event_metadata.get("reason") == "invalid_pdf"
                for event in events
            )
            == 1
        )
        assert all(event.actor_username == "admin" for event in events)

    finally:
        await client.aclose()
        await engine.dispose()


@requires_lote_pdf
async def test_rejected_batch_rolls_back_the_auto_created_course(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    client, session_factory, engine, admin_headers = await _prepare_application(
        monkeypatch, tmp_path
    )

    async def fail_persist(*_args: object, **_kwargs: object) -> None:
        raise PdfProcessingError("simulated persistence failure")

    monkeypatch.setattr(
        "report_cards.endpoints.persist_processed_batches", fail_persist
    )
    try:
        rejected = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "batch.pdf",
                    LOT_PDF.read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert rejected.status_code == 422

        async with session_factory() as session:
            assert list(await session.scalars(select(Course))) == []
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
        assert [(event.action, event.result) for event in events] == [
            ("batch.import", "failure")
        ]
    finally:
        await client.aclose()
        await engine.dispose()


@requires_lote_pdf
async def test_unexpected_batch_failure_is_audited_and_rolled_back(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    client, session_factory, engine, admin_headers = await _prepare_application(
        monkeypatch, tmp_path
    )

    async def fail_persist(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("simulated storage failure")

    monkeypatch.setattr(
        "report_cards.endpoints.persist_processed_batches", fail_persist
    )
    try:
        failed = await client.post(
            "/api/v1/report-cards/batches",
            files={
                "file": (
                    "batch.pdf",
                    LOT_PDF.read_bytes(),
                    "application/pdf",
                )
            },
            headers=admin_headers,
        )
        assert failed.status_code == 500

        async with session_factory() as session:
            assert list(await session.scalars(select(Course))) == []
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
    finally:
        await client.aclose()
        await engine.dispose()

    assert [(event.action, event.result) for event in events] == [
        ("batch.import", "failure")
    ]
    assert events[0].event_metadata == {"reason": "unexpected_error"}
