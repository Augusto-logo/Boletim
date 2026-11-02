import httpx
import pytest

from api.v1.app import application

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_health_reports_process_status() -> None:
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_swagger_ui_is_available() -> None:
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/docs")

    assert response.status_code == 200
    assert "Swagger UI" in response.text
    assert "/api/openapi" in response.text


async def test_openapi_document_is_available() -> None:
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/openapi")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Boletim API"
    assert "/api/v1/health" in response.json()["paths"]
    assert "/api/v1/health-db" in response.json()["paths"]
    assert "/health/" not in response.json()["paths"]
