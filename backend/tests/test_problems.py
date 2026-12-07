import httpx
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

from api.v1.problems import (
    http_exception_handler,
    request_validation_exception_handler,
    unhandled_exception_handler,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class Payload(BaseModel):
    username: str = Field(min_length=1)


class ReportCardPayload(BaseModel):
    report_card_id: int


def create_test_app() -> FastAPI:
    app = FastAPI()
    app.add_exception_handler(
        HTTPException,
        http_exception_handler,  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        Exception,
        unhandled_exception_handler,
    )

    @app.post("/payload")
    async def payload(data: Payload) -> dict[str, str]:
        return {"username": data.username}

    @app.post("/report-cards")
    async def report_cards(data: ReportCardPayload) -> dict[str, int]:
        return {"report_card_id": data.report_card_id}

    @app.get("/http-error")
    async def http_error() -> None:
        raise HTTPException(status_code=409, detail="Conflito amigável.")

    @app.get("/unexpected")
    async def unexpected() -> None:
        raise RuntimeError("internal secret")

    app.add_exception_handler(
        RequestValidationError,
        request_validation_exception_handler,  # type: ignore[arg-type]
    )
    return app


async def test_validation_uses_problem_details_with_field_errors() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_test_app()), base_url="http://test"
    ) as client:
        response = await client.post("/payload", json={"username": ""})

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json() == {
        "type": "about:blank",
        "title": "Dados inválidos",
        "status": 422,
        "detail": "Revise os campos informados.",
        "errors": [{"field": "username", "message": "Username inválido."}],
    }


async def test_validation_reports_the_direct_field_name() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_test_app()), base_url="http://test"
    ) as client:
        response = await client.post(
            "/report-cards", json={"report_card_id": "invalid"}
        )

    assert response.status_code == 422
    assert response.json()["errors"] == [
        {"field": "report_card_id", "message": "Boletim inválido."}
    ]


async def test_http_error_is_problem_details_and_preserves_detail() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_test_app()), base_url="http://test"
    ) as client:
        response = await client.get("/http-error")

    assert response.status_code == 409
    assert response.json()["detail"] == "Conflito amigável."
    assert response.json()["status"] == 409


async def test_unexpected_error_does_not_expose_internal_details() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(
            app=create_test_app(), raise_app_exceptions=False
        ),
        base_url="http://test",
    ) as client:
        response = await client.get("/unexpected")

    assert response.status_code == 500
    assert "internal secret" not in response.text
    assert response.json()["detail"] == (
        "Ocorreu um erro inesperado. Tente novamente mais tarde."
    )
