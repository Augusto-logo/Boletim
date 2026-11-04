from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import AccountRole, User, UserCourseAssignment
from accounts.security import hash_password
from api.v1.application import create_application
from core.database import get_session

pytestmark = pytest.mark.anyio
FIXTURE_PDF = Path(__file__).parents[2] / "docs" / "SJIT-Nutrition.pdf"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_report_card_routes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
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
                    role=AccountRole.ADMINISTRATOR.value,
                    is_super_user=True,
                ),
                User(
                    username="teacher",
                    password_hash=hash_password("teacher-password"),
                    role=AccountRole.PROFESSOR.value,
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
        teacher_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "teacher", "password": "teacher-password"},
        )
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }
        teacher_headers = {
            "Authorization": f"Bearer {teacher_login.json()['access_token']}"
        }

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
        async with session_factory() as session:
            session.add(UserCourseAssignment(user_id=2, course_id=course_id))
            await session.commit()

        unset_period = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1",
            headers=teacher_headers,
        )
        assert unset_period.status_code == 409

        teacher_cannot_set_period = await client.put(
            "/api/v1/report-cards/current-period",
            json={"academic_year": 2025, "academic_term": 1},
            headers=teacher_headers,
        )
        assert teacher_cannot_set_period.status_code == 403

        set_period = await client.put(
            "/api/v1/report-cards/current-period",
            json={"academic_year": 2025, "academic_term": 1},
            headers=admin_headers,
        )
        assert set_period.status_code == 200
        assert set_period.json() == {"academic_year": 2025, "academic_term": 1}

        get_period = await client.get(
            "/api/v1/report-cards/current-period", headers=teacher_headers
        )
        assert get_period.status_code == 200

        upload_as_teacher = await client.post(
            "/api/v1/report-cards/batches",
            files={"file": ("batch.pdf", FIXTURE_PDF.read_bytes(), "application/pdf")},
            headers=teacher_headers,
        )
        assert upload_as_teacher.status_code == 403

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

        listed_by_teacher = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1",
            headers=teacher_headers,
        )
        assert listed_by_teacher.status_code == 200
        assert len(listed_by_teacher.json()) == 41
        assert listed_by_teacher.json()[0]["student_name"]
        assert isinstance(listed_by_teacher.json()[0]["report_card_id"], int)
        assert "storage_key" not in listed_by_teacher.json()[0]

        partial_period = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1&academic_year=2025",
            headers=teacher_headers,
        )
        assert partial_period.status_code == 422

        explicit_period = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1&academic_year=2025&academic_term=1",
            headers=teacher_headers,
        )
        assert explicit_period.status_code == 200

        invalid_term = await client.get(
            f"/api/v1/report-cards?course_id={course_id}&class_name=I1SJITAGM1&academic_year=2025&academic_term=4",
            headers=teacher_headers,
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

    await engine.dispose()
