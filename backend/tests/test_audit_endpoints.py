"""Autorização, filtros e paginação da consulta de auditoria."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, cast

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import User
from accounts.security import hash_password
from api.v1.application import create_application
from audit.config import AUDIT_RESULT_LABELS, AuditAction, AuditResult, AuditTargetType
from audit.models import AuditEvent
from core.database import get_session

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


BASE_TIME = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)


def make_event(
    *,
    occurred_at: datetime = BASE_TIME,
    actor_username: str = "admin",
    actor_display_name: str | None = "Administrador",
    action: AuditAction = AuditAction.ACCOUNT_CREATE,
    result: AuditResult = AuditResult.SUCCESS,
    target_type: AuditTargetType = AuditTargetType.USER,
    target_label: str = "Conta de teste",
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    return AuditEvent(
        occurred_at=occurred_at,
        actor_username=actor_username,
        actor_display_name=actor_display_name,
        action=action.value,
        result=result.value,
        target_type=target_type.value,
        target_label=target_label,
        event_metadata=metadata or {},
    )


async def login(
    client: httpx.AsyncClient, username: str, password: str
) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/token",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@asynccontextmanager
async def audit_client(
    events: list[AuditEvent],
) -> AsyncIterator[tuple[httpx.AsyncClient, dict[str, str], dict[str, str]]]:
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
                    name="Administrador",
                    password_hash=hash_password("admin-password"),
                    is_super_user=True,
                ),
                User(
                    username="servidor",
                    name="Servidor",
                    password_hash=hash_password("user-password"),
                    is_first_password_changed=True,
                ),
            ]
        )
        session.add_all(events)
        await session.commit()

    application = create_application()

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = override_session
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application), base_url="http://test"
        ) as client:
            admin_headers = await login(client, "admin", "admin-password")
            user_headers = await login(client, "servidor", "user-password")
            yield client, admin_headers, user_headers
    finally:
        await engine.dispose()


async def test_audit_queries_are_restricted_to_the_super_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    async with audit_client([]) as (client, admin_headers, user_headers):
        unauthenticated = await client.get("/api/v1/audit-events")
        assert unauthenticated.status_code == 401

        forbidden_list = await client.get("/api/v1/audit-events", headers=user_headers)
        assert forbidden_list.status_code == 403
        assert forbidden_list.json()["detail"] == "Acesso restrito ao Superusuário."

        forbidden_options = await client.get(
            "/api/v1/audit-events/options", headers=user_headers
        )
        assert forbidden_options.status_code == 403

        empty_page = await client.get("/api/v1/audit-events", headers=admin_headers)
        assert empty_page.status_code == 200
        assert empty_page.json() == {
            "items": [],
            "page": 1,
            "page_size": 25,
            "total": 0,
            "pages": 0,
        }

        write_attempt = await client.post("/api/v1/audit-events", headers=admin_headers)
        assert write_attempt.status_code == 405


async def test_audit_options_use_the_closed_vocabularies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    async with audit_client([]) as (client, admin_headers, _user_headers):
        response = await client.get(
            "/api/v1/audit-events/options", headers=admin_headers
        )
        assert response.status_code == 200
        options = response.json()
        assert [option["value"] for option in options["actions"]] == [
            action.value for action in AuditAction
        ]
        assert [option["value"] for option in options["results"]] == [
            result.value for result in AuditResult
        ]
        assert [option["value"] for option in options["target_types"]] == [
            target.value for target in AuditTargetType
        ]
        assert options["results"][0] == {
            "value": "success",
            "label": AUDIT_RESULT_LABELS[AuditResult.SUCCESS],
        }


async def test_audit_filters_search_and_date_range(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    events = [
        make_event(
            occurred_at=datetime(2026, 3, 9, 10, 0, tzinfo=UTC),
            target_label="Conta nova",
        ),
        make_event(
            occurred_at=datetime(2026, 3, 10, 8, 0, tzinfo=UTC),
            actor_username="servidor",
            actor_display_name="Servidor Um",
            action=AuditAction.COURSE_CREATE,
            result=AuditResult.FAILURE,
            target_type=AuditTargetType.COURSE,
            target_label="Curso 100% novo",
        ),
        make_event(
            occurred_at=datetime(2026, 3, 10, 12, 0, tzinfo=UTC),
            action=AuditAction.REPORT_CARD_SEND,
            result=AuditResult.UNCERTAIN,
            target_type=AuditTargetType.REPORT_CARD,
            target_label="Aluno_1A",
        ),
        make_event(
            occurred_at=datetime(2026, 3, 10, 23, 59, 59, tzinfo=UTC),
            actor_username="outro",
            actor_display_name=None,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label="Lote A",
        ),
        make_event(
            occurred_at=datetime(2026, 3, 11, 0, 0, tzinfo=UTC),
            action=AuditAction.ACADEMIC_PERIOD_UPDATE,
            target_type=AuditTargetType.ACADEMIC_PERIOD,
            target_label="2026/1",
        ),
        make_event(
            occurred_at=datetime(2026, 3, 11, 9, 0, tzinfo=UTC),
            action=AuditAction.ACCOUNT_UPDATE,
            target_label="Conta 100 concluída",
        ),
        make_event(
            occurred_at=datetime(2026, 3, 11, 10, 0, tzinfo=UTC),
            action=AuditAction.COURSE_UPDATE,
            target_type=AuditTargetType.COURSE,
            target_label="AlunoX1A",
        ),
    ]

    async with audit_client(events) as (client, admin_headers, _user_headers):

        async def query(**params: object) -> list[dict[str, Any]]:
            response = await client.get(
                "/api/v1/audit-events",
                headers=admin_headers,
                params={key: str(value) for key, value in params.items()},
            )
            assert response.status_code == 200, response.text
            return cast(list[dict[str, Any]], response.json()["items"])

        by_actor = await query(actor="servidor")
        assert [item["target_label"] for item in by_actor] == ["Curso 100% novo"]

        by_action = await query(action="report_card.send")
        assert [item["target_label"] for item in by_action] == ["Aluno_1A"]

        by_result = await query(result="failure")
        assert [item["target_label"] for item in by_result] == ["Curso 100% novo"]

        by_target_type = await query(target_type="batch")
        assert [item["target_label"] for item in by_target_type] == ["Lote A"]

        same_day = await query(date_from="2026-03-10", date_to="2026-03-10")
        assert [item["target_label"] for item in same_day] == [
            "Lote A",
            "Aluno_1A",
            "Curso 100% novo",
        ]

        combined = await query(actor="Administrador", action="account.update")
        assert [item["target_label"] for item in combined] == ["Conta 100 concluída"]

        textual = await query(q="Conta 100")
        assert [item["target_label"] for item in textual] == ["Conta 100 concluída"]

        literal_percent = await query(q="%")
        assert [item["target_label"] for item in literal_percent] == ["Curso 100% novo"]

        literal_underscore = await query(q="_")
        assert [item["target_label"] for item in literal_underscore] == ["Aluno_1A"]


async def test_audit_pagination_and_ordering_are_stable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    events = [make_event(target_label=f"Evento {index}") for index in range(5)]

    async with audit_client(events) as (client, admin_headers, _user_headers):
        pages: list[list[int]] = []
        for page in (1, 2, 3):
            response = await client.get(
                "/api/v1/audit-events",
                headers=admin_headers,
                params={"page": page, "page_size": 2},
            )
            assert response.status_code == 200
            payload = response.json()
            assert payload["page"] == page
            assert payload["page_size"] == 2
            assert payload["total"] == 5
            assert payload["pages"] == 3
            pages.append([item["id"] for item in payload["items"]])

        assert [len(items) for items in pages] == [2, 2, 1]
        assert pages[0] > pages[1] > pages[2]
        assert sorted(item_id for items in pages for item_id in items) == [
            1,
            2,
            3,
            4,
            5,
        ]


async def test_audit_query_rejects_invalid_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    async with audit_client([]) as (client, admin_headers, _user_headers):
        invalid_page = await client.get(
            "/api/v1/audit-events", headers=admin_headers, params={"page": 0}
        )
        assert invalid_page.status_code == 422

        invalid_page_size = await client.get(
            "/api/v1/audit-events", headers=admin_headers, params={"page_size": 101}
        )
        assert invalid_page_size.status_code == 422

        invalid_action = await client.get(
            "/api/v1/audit-events",
            headers=admin_headers,
            params={"action": "unknown"},
        )
        assert invalid_action.status_code == 422

        invalid_result = await client.get(
            "/api/v1/audit-events",
            headers=admin_headers,
            params={"result": "unknown"},
        )
        assert invalid_result.status_code == 422

        invalid_target = await client.get(
            "/api/v1/audit-events",
            headers=admin_headers,
            params={"target_type": "unknown"},
        )
        assert invalid_target.status_code == 422

        invalid_date = await client.get(
            "/api/v1/audit-events",
            headers=admin_headers,
            params={"date_from": "2026-02-30"},
        )
        assert invalid_date.status_code == 422

        inverted_range = await client.get(
            "/api/v1/audit-events",
            headers=admin_headers,
            params={"date_from": "2026-03-11", "date_to": "2026-03-10"},
        )
        assert inverted_range.status_code == 422
        assert inverted_range.json()["errors"] == [
            {
                "field": "date_to",
                "message": "A data final deve ser posterior ou igual à data inicial.",
            }
        ]
