from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

import courses.services
from accounts.models import User
from accounts.security import hash_password
from api.v1.application import create_application
from audit.models import AuditEvent
from audit.schemas import AuditActor
from core.database import get_session
from courses.models import Course
from courses.services import get_or_create_course
from report_cards.models import ReportCard, ReportCardBatch

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_super_user_manages_courses_and_users_read_the_catalog(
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
        user_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "servidor", "password": "user-password"},
        )
        user_headers = {"Authorization": f"Bearer {user_login.json()['access_token']}"}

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

        user_cannot_create = await client.post(
            "/api/v1/courses",
            json={"name": "Outro Curso"},
            headers=user_headers,
        )
        assert user_cannot_create.status_code == 403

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

        user_reads_catalog = await client.get("/api/v1/courses", headers=user_headers)
        assert user_reads_catalog.status_code == 200
        assert user_reads_catalog.json() == [course]

        user_reads_course = await client.get(
            f"/api/v1/courses/{course['id']}", headers=user_headers
        )
        assert user_reads_course.status_code == 200
        unauthenticated_catalog = await client.get("/api/v1/courses")
        unauthenticated_course = await client.get(f"/api/v1/courses/{course['id']}")
        assert unauthenticated_catalog.status_code == 401
        assert unauthenticated_course.status_code == 401

        updated = await client.patch(
            f"/api/v1/courses/{course['id']}",
            json={"name": "Curso Novo"},
            headers=admin_headers,
        )
        assert updated.status_code == 200
        assert updated.json()["name"] == "Curso Novo"

        user_cannot_update = await client.patch(
            f"/api/v1/courses/{course['id']}",
            json={"name": "Curso do Usuário"},
            headers=user_headers,
        )
        assert user_cannot_update.status_code == 403

        listed = await client.get("/api/v1/courses", headers=admin_headers)
        assert listed.json() == [updated.json()]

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

        user_cannot_delete = await client.delete(
            f"/api/v1/courses/{course['id']}", headers=user_headers
        )
        assert user_cannot_delete.status_code == 403

        partial_delete = await client.delete(
            f"/api/v1/courses/{course['id']}", headers=admin_headers
        )
        assert partial_delete.status_code == 200
        partial_summary = partial_delete.json()
        assert partial_summary["deleted"] is False
        assert partial_summary["initial_batch_count"] == 1
        assert partial_summary["initial_report_card_count"] == 1
        assert "initial_assignment_count" not in partial_summary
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

        async with session_factory() as session:
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
        actions = [event.action for event in events]
        assert actions.count("course.create") == 2
        assert {
            event.result for event in events if event.action == "course.create"
        } == {"success", "failure"}
        assert actions.count("course.update") == 1
        assert actions.count("course.delete") == 2
        delete_events = [event for event in events if event.action == "course.delete"]
        assert [event.result for event in delete_events] == ["failure", "success"]
        assert all(event.target_label == "Curso Novo" for event in delete_events)
        assert all(event.actor_username == "admin" for event in events)

    await engine.dispose()


async def test_get_or_create_course_reuses_normalized_name() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    actor = AuditActor(user_id=1, username="admin", display_name=None)

    async with session_factory() as session:
        first = await get_or_create_course(session, "  Agropecuária  ", actor)
        await session.commit()
        first_id = first.id
        reused = await get_or_create_course(session, "agropecuária", actor)
        await session.commit()
        assert reused.id == first_id
        assert len(list(await session.scalars(select(Course)))) == 1
        events = list(await session.scalars(select(AuditEvent).order_by("id")))

    assert [(event.action, event.result) for event in events] == [
        ("course.create", "success")
    ]
    assert events[0].event_metadata == {"origin": "batch_import"}

    await engine.dispose()


async def test_get_or_create_course_recovers_from_unique_conflict() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    actor = AuditActor(user_id=1, username="admin", display_name=None)

    async with session_factory() as seed:
        seed.add(Course(name="Agropecuária", normalized_name="agropecuária"))
        await seed.commit()

    class MissFirstScalar:
        def __init__(self, session: AsyncSession) -> None:
            self._session = session
            self.calls = 0

        def __getattr__(self, name: str) -> Any:
            return getattr(self._session, name)

        async def scalar(self, statement: Any) -> Any:
            self.calls += 1
            if self.calls == 1:
                return None
            return await self._session.scalar(statement)

    async with session_factory() as session:
        racing_session = MissFirstScalar(session)
        course = await get_or_create_course(
            racing_session,  # type: ignore[arg-type]
            "AGROPECUÁRIA",
            actor,
        )
        await session.commit()
        assert course.name == "Agropecuária"

    async with session_factory() as session:
        assert len(list(await session.scalars(select(Course)))) == 1
        events = list(await session.scalars(select(AuditEvent).order_by("id")))
    assert [event.action for event in events] == []

    await engine.dispose()
