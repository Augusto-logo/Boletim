import asyncio
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from api.v1.application import create_application
from api.v1.system import services
from core import database

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class FakeConnection:
    def __init__(self, execute: AsyncMock | None = None) -> None:
        self.execute = execute or AsyncMock()

    async def __aenter__(self) -> "FakeConnection":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


def fake_engine(execute: AsyncMock | None = None) -> MagicMock:
    engine = MagicMock(spec=AsyncEngine)
    engine.connect.return_value = FakeConnection(execute)
    engine.dispose = AsyncMock()
    return engine


async def test_database_health_returns_ok_when_query_succeeds() -> None:
    assert await services.check_database_health(fake_engine()) is True


async def test_database_health_returns_false_when_query_fails() -> None:
    execute = AsyncMock(side_effect=SQLAlchemyError("private connection detail"))
    assert await services.check_database_health(fake_engine(execute)) is False


async def test_health_db_endpoint_returns_200_when_database_is_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(services, "check_database_health", AsyncMock(return_value=True))
    application = create_application()
    application.state.database_engine = object()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/health-db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_db_endpoint_returns_503_without_error_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        services, "check_database_health", AsyncMock(return_value=False)
    )
    application = create_application()
    application.state.database_engine = object()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/health-db")

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json() == {
        "type": "about:blank",
        "title": "Serviço indisponível",
        "status": 503,
        "detail": "Ocorreu um erro inesperado. Tente novamente mais tarde.",
    }


async def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL must be configured"):
        database.get_database_url()


async def test_database_initialization_retries_transient_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/db")
    execute = AsyncMock(
        side_effect=[SQLAlchemyError("temporary"), SQLAlchemyError("temporary"), None]
    )
    engine = fake_engine(execute)
    sleep = AsyncMock()
    monkeypatch.setattr(database, "create_async_engine", MagicMock(return_value=engine))
    monkeypatch.setattr(asyncio, "sleep", sleep)

    initialized_engine = await database.initialize_database()

    assert initialized_engine is engine
    assert execute.await_count == 3
    assert sleep.await_count == 2


async def test_database_initialization_disposes_engine_after_final_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/db")
    execute = AsyncMock(side_effect=SQLAlchemyError("unavailable"))
    engine = fake_engine(execute)
    monkeypatch.setattr(database, "create_async_engine", MagicMock(return_value=engine))
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())

    with pytest.raises(SQLAlchemyError):
        await database.initialize_database()

    assert execute.await_count == database.DATABASE_CONNECT_ATTEMPTS
    engine.dispose.assert_awaited_once()


async def test_database_shutdown_disposes_engine() -> None:
    engine = fake_engine()

    await database.shutdown_database(engine)

    engine.dispose.assert_awaited_once()
