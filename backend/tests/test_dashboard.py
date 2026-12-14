from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import User
from accounts.security import hash_password
from api.v1.application import create_application
from core.database import get_session

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_dashboard_counts_all_users_excluding_the_super_user(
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
                    password_hash=hash_password("initial-password"),
                    is_super_user=True,
                    is_first_password_changed=True,
                ),
                User(
                    username="active-user",
                    password_hash=hash_password("user-password"),
                    is_first_password_changed=True,
                ),
                User(
                    username="deactivated-user",
                    password_hash=hash_password("user-password"),
                    is_first_password_changed=True,
                    is_deleted=True,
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
        login = await client.post(
            "/api/v1/auth/token",
            data={"username": "admin", "password": "initial-password"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        summary = await client.get("/api/v1/dashboard", headers=headers)
        assert summary.status_code == 200
        assert summary.json() == {"user_count": 2}

        user_management = await client.get("/api/v1/accounts/users", headers=headers)
        assert user_management.status_code == 200

    await engine.dispose()


async def test_dashboard_is_readable_before_initial_password(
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
        session.add(
            User(
                username="usuario",
                password_hash=hash_password("initial-password"),
            )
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
        login = await client.post(
            "/api/v1/auth/token",
            data={"username": "usuario", "password": "initial-password"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        summary = await client.get("/api/v1/dashboard", headers=headers)
        assert summary.status_code == 200
        assert summary.json() == {"user_count": 1}

        user_management = await client.get("/api/v1/accounts/users", headers=headers)
        assert user_management.status_code == 403

        unauthenticated = await client.get("/api/v1/dashboard")
        assert unauthenticated.status_code == 401

    await engine.dispose()
