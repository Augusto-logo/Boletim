from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import AccountRole, User
from accounts.security import hash_password
from api.v1.application import create_application
from core.database import get_session

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_administrator_manages_courses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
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
                    role=AccountRole.ADMINISTRATOR.value,
                    is_super_user=True,
                ),
                User(
                    username="teacher",
                    password_hash=hash_password("teacher-password"),
                    role=AccountRole.PROFESSOR.value,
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

        deleted = await client.delete(
            f"/api/v1/courses/{course['id']}", headers=admin_headers
        )
        assert deleted.status_code == 204

    await engine.dispose()
