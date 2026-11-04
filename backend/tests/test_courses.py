from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

import courses.services
from accounts.models import AccountRole, User, UserCourseAssignment
from accounts.security import hash_password
from api.v1.application import create_application
from core.database import get_session
from courses.models import Course
from report_cards.models import ReportCard, ReportCardBatch

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_administrator_manages_courses(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    monkeypatch.setenv("REPORT_CARD_STORAGE_DIR", str(tmp_path / "report-cards"))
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
        teacher_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "teacher", "password": "teacher-password"},
        )
        teacher_headers = {
            "Authorization": f"Bearer {teacher_login.json()['access_token']}"
        }
        teacher_courses = await client.get("/api/v1/courses", headers=teacher_headers)
        assert teacher_courses.status_code == 403

        admin_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "admin", "password": "admin-password"},
        )
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }

        created = await client.post(
            "/api/v1/courses",
            json={"name": "  Teste   do Curso "},
            headers=admin_headers,
        )
        assert created.status_code == 201
        course = created.json()
        assert course["name"] == "Teste do Curso"

        duplicate = await client.post(
            "/api/v1/courses",
            json={"name": "teste do curso"},
            headers=admin_headers,
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["errors"] == [
            {
                "field": "name",
                "message": "Já existe um curso com esse nome.",
            }
        ]

        fetched = await client.get(
            f"/api/v1/courses/{course['id']}", headers=admin_headers
        )
        assert fetched.json() == course

        updated = await client.patch(
            f"/api/v1/courses/{course['id']}",
            json={"name": "Curso Novo"},
            headers=admin_headers,
        )
        assert updated.status_code == 200
        assert updated.json()["name"] == "Curso Novo"

        listed = await client.get("/api/v1/courses", headers=admin_headers)
        assert listed.json() == [updated.json()]

        professor = await client.post(
            "/api/v1/accounts/users",
            json={
                "username": "assigned-teacher",
                "password": "teacher-password",
                "role": "professor",
                "course_ids": [course["id"]],
            },
            headers=admin_headers,
        )
        assert professor.status_code == 201
        assert professor.json()["course_ids"] == [course["id"]]

        assigned_users = await client.get(
            f"/api/v1/accounts/users/{professor.json()['id']}",
            headers=admin_headers,
        )
        assert assigned_users.json()["course_ids"] == [course["id"]]

        invalid_assignment = await client.post(
            "/api/v1/accounts/users",
            json={
                "username": "invalid-teacher",
                "password": "teacher-password",
                "role": "professor",
                "course_ids": [9999],
            },
            headers=admin_headers,
        )
        assert invalid_assignment.status_code == 422

        updated_professor = await client.patch(
            f"/api/v1/accounts/users/{professor.json()['id']}",
            json={"course_ids": []},
            headers=admin_headers,
        )
        assert updated_professor.status_code == 200
        assert updated_professor.json()["course_ids"] == []

        async with session_factory() as session:
            course_record = await session.get(Course, course["id"])
            assert course_record is not None
            batch = ReportCardBatch(
                course_id=course["id"],
                class_name="Turma A",
                academic_year=2026,
                academic_term=1,
            )
            session.add(batch)
            await session.flush()
            assert batch.id is not None
            session.add(
                ReportCard(
                    batch_id=batch.id,
                    student_name="Ana Silva",
                    display_name="Ana Silva",
                    storage_key="missing.pdf",
                )
            )
            session.add(UserCourseAssignment(user_id=2, course_id=course["id"]))
            await session.commit()

        report_storage = tmp_path / "report-cards"
        report_storage.mkdir(parents=True, exist_ok=True)
        (report_storage / "missing.pdf").write_bytes(b"private pdf")

        def fail_file_removal(_path: Path) -> None:
            raise OSError("simulated filesystem error")

        original_file_removal = courses.services._remove_report_card_file
        monkeypatch.setattr(
            courses.services, "_remove_report_card_file", fail_file_removal
        )

        partial_delete = await client.delete(
            f"/api/v1/courses/{course['id']}", headers=admin_headers
        )
        assert partial_delete.status_code == 200
        partial_summary = partial_delete.json()
        assert partial_summary["deleted"] is False
        assert partial_summary["initial_batch_count"] == 1
        assert partial_summary["initial_report_card_count"] == 1
        assert partial_summary["initial_assignment_count"] == 1
        assert partial_summary["deleted_assignment_count"] == 1
        assert partial_summary["remaining_batch_count"] == 1
        assert partial_summary["remaining_report_card_count"] == 1
        assert partial_summary["errors"]
        assert partial_summary["error_count"] == len(partial_summary["errors"])

        monkeypatch.setattr(
            courses.services, "_remove_report_card_file", original_file_removal
        )
        successful_delete = await client.delete(
            f"/api/v1/courses/{course['id']}", headers=admin_headers
        )
        assert successful_delete.status_code == 200
        successful_summary = successful_delete.json()
        assert successful_summary["deleted"] is True
        assert successful_summary["deleted_batch_count"] == 1
        assert successful_summary["deleted_report_card_count"] == 1
        assert successful_summary["deleted_file_count"] == 1

        missing_course = await client.get(
            f"/api/v1/courses/{course['id']}", headers=admin_headers
        )
        assert missing_course.status_code == 404

        administrator_assignment = await client.post(
            "/api/v1/accounts/users",
            json={
                "username": "assigned-admin",
                "password": "admin-password",
                "role": "administrator",
                "course_ids": [course["id"]],
            },
            headers=admin_headers,
        )
        assert administrator_assignment.status_code == 422

    await engine.dispose()
