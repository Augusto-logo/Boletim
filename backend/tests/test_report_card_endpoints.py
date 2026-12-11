from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import User
from accounts.security import hash_password
from api.v1.application import create_application
from core.database import get_session
from report_cards.models import ReportCard, ReportCardBatch
from report_cards.services import _remove_report_card_file

pytestmark = pytest.mark.anyio
FIXTURE_PDF = Path(__file__).parents[2] / "docs" / "SJIT-Nutrition.pdf"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_report_card_routes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    if not FIXTURE_PDF.exists():
        pytest.skip("local institutional PDF unavailable")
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

        unregistered_course = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.pdf", FIXTURE_PDF.read_bytes(), "application/pdf")},
            headers=admin_headers,
        )
        assert unregistered_course.status_code == 422
        assert unregistered_course.json()["detail"] == (
            "O curso informado no PDF não está cadastrado."
        )

        created_course = await client.post(
            "/api/v1/courses",
            json={"name": "Agrimensura"},
            headers=admin_headers,
        )
        assert created_course.status_code == 201
        course_id = created_course.json()["id"]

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
            files={"file": ("batch.pdf", FIXTURE_PDF.read_bytes(), "application/pdf")},
            headers=user_headers,
        )
        assert upload_as_user.status_code == 403

        created = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.pdf", FIXTURE_PDF.read_bytes(), "application/pdf")},
            headers=admin_headers,
        )
        assert created.status_code == 201
        assert created.json() == {
            "batch_id": 1,
            "course": "Agrimensura",
            "class_name": "I1SJITAGM1",
            "academic_year": 2025,
            "academic_term": 1,
            "report_count": 41,
        }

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
            files={"file": ("batch.pdf", FIXTURE_PDF.read_bytes(), "application/pdf")},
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

    await engine.dispose()
