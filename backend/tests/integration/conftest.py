"""Shared HTTP and PostgreSQL fixtures for full-stack integration tests."""

import asyncio
import os
import time
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


@pytest.fixture(scope="session")
def base_url() -> str:
    url = os.getenv("BOLETIM_INTEGRATION_BASE_URL")
    if not url:
        pytest.skip("BOLETIM_INTEGRATION_BASE_URL is not configured")
    return url.rstrip("/")


@pytest.fixture(scope="session", autouse=True)
def ensure_integration_marker() -> None:
    if not os.getenv("BOLETIM_INTEGRATION_BASE_URL"):
        pytest.skip("integration environment is not configured")


@pytest.fixture(scope="session", autouse=True)
def verify_postgres_ready() -> None:
    database_url = os.getenv("TEST_POSTGRES_URL")
    if not database_url:
        pytest.skip("TEST_POSTGRES_URL is not configured")

    async def wait_for_database() -> None:
        engine = create_async_engine(database_url)
        deadline = time.monotonic() + 45
        try:
            while True:
                try:
                    async with engine.connect() as connection:
                        await connection.execute(text("SELECT 1"))
                    return
                except Exception:
                    if time.monotonic() >= deadline:
                        raise
                    await asyncio.sleep(0.5)
        finally:
            await engine.dispose()

    asyncio.run(wait_for_database())


@pytest.fixture
async def client(base_url: str) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(base_url=base_url, timeout=180) as test_client:
        yield test_client


@pytest.fixture
async def admin_headers(client: httpx.AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/token",
        data={"username": "admin", "password": "admin"},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def user_headers(client: httpx.AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/token",
        data={"username": "integration-user", "password": "UserPass123!"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def _login_admin(client: httpx.AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/token", data={"username": "admin", "password": "admin"}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
