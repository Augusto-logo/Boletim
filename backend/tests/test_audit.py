"""Audit service, schema, and append-only protection tests."""

import asyncio
import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.models import User
from accounts.security import hash_password
from audit.config import AuditAction, AuditResult, AuditTargetType
from audit.models import AuditEvent
from audit.services import mask_phone, record_event, sanitize_metadata

BACKEND_DIR = Path(__file__).parents[1]
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.parametrize(
    ("phone", "expected"),
    [
        ("5511999999999", "5511*****9999"),
        ("551199999999", "5511****9999"),
        ("+5511999999999", "5511*****9999"),
    ],
)
def test_phone_masking_preserves_country_area_and_last_four(
    phone: str, expected: str
) -> None:
    assert mask_phone(phone) == expected


def test_sanitize_metadata_drops_secrets_and_masks_nested_phones() -> None:
    sanitized = sanitize_metadata(
        {
            "phone": "5511999999999",
            "password": "do-not-store",
            "token": "do-not-store",
            "stack_trace": "do-not-store",
            "nested": {
                "phone_number": "5511999999999",
                "pdf_content": "do-not-store",
                "safe": 1,
            },
            "items": [{"authorization": "Bearer secret", "report_count": 2}],
        }
    )

    assert sanitized == {
        "phone": "5511*****9999",
        "nested": {"phone_number": "5511*****9999", "safe": 1},
        "items": [{"report_count": 2}],
    }


async def test_record_event_snapshots_actor_and_survives_account_deletion() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with session_factory() as session:
        actor = User(
            username="admin",
            name="Administrador",
            password_hash=hash_password("admin-password"),
            is_super_user=True,
        )
        session.add(actor)
        await session.commit()
        await session.refresh(actor)
        actor_id = actor.id

        event = await record_event(
            session,
            actor=actor,
            action=AuditAction.ACCOUNT_CREATE,
            target_type=AuditTargetType.USER,
            target_id=42,
            target_label="nova-conta",
            metadata={
                "password": "do-not-store",
                "token": "do-not-store",
                "phone": "5511999999999",
                "report_count": 2,
            },
        )
        await session.commit()

        stored = await session.get(AuditEvent, event.id)
        assert stored is not None
        assert stored.actor_user_id == actor_id
        assert stored.actor_username == "admin"
        assert stored.actor_display_name == "Administrador"
        assert stored.action == "account.create"
        assert stored.target_type == "user"
        assert stored.target_id == "42"
        assert stored.target_label == "nova-conta"
        assert stored.result == "success"
        assert stored.event_metadata == {
            "phone": "5511*****9999",
            "report_count": 2,
        }

        await session.delete(actor)
        await session.commit()
        assert await session.get(AuditEvent, event.id) is not None

    await engine.dispose()


async def test_result_outside_closed_vocabulary_is_rejected() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with session_factory() as session:
        session.add(
            AuditEvent(
                actor_username="admin",
                action="account.create",
                target_type="user",
                target_label="conta",
                result="invalid",
            )
        )
        with pytest.raises(Exception, match="CHECK constraint failed"):
            await session.commit()

    await engine.dispose()


def test_sqlite_migration_installs_append_only_triggers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "audit.sqlite"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{database_path}")
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO audit_events "
                    "(actor_username, action, target_type, target_label, result) "
                    "VALUES ('admin', 'account.create', 'user', 'conta', 'success')"
                )
            )
        with pytest.raises(DBAPIError, match="append-only"):
            with engine.begin() as connection:
                connection.execute(text("UPDATE audit_events SET result = 'failure'"))
        with pytest.raises(DBAPIError, match="append-only"):
            with engine.begin() as connection:
                connection.execute(text("DELETE FROM audit_events"))
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM audit_events")) == 1
    finally:
        engine.dispose()


def test_postgres_migration_installs_append_only_trigger(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = os.getenv("TEST_POSTGRES_URL")
    if not database_url:
        pytest.skip("TEST_POSTGRES_URL is not configured")
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    command.upgrade(config, "head")

    async def scenario() -> None:
        engine = create_async_engine(database_url)
        try:
            async with engine.connect() as connection:
                transaction = await connection.begin()
                event_id = await connection.scalar(
                    text(
                        "INSERT INTO audit_events "
                        "(actor_username, action, target_type, target_label, result) "
                        "VALUES ('admin', 'account.create', 'user', 'conta', "
                        "'success') RETURNING id"
                    )
                )
                with pytest.raises(DBAPIError, match="append-only"):
                    await connection.execute(
                        text(
                            "UPDATE audit_events SET result = 'failure' "
                            "WHERE id = :event_id"
                        ),
                        {"event_id": event_id},
                    )
                await transaction.rollback()

            async with engine.connect() as connection:
                transaction = await connection.begin()
                event_id = await connection.scalar(
                    text(
                        "INSERT INTO audit_events "
                        "(actor_username, action, target_type, target_label, result) "
                        "VALUES ('admin', 'account.create', 'user', 'conta', "
                        "'success') RETURNING id"
                    )
                )
                with pytest.raises(DBAPIError, match="append-only"):
                    await connection.execute(
                        text("DELETE FROM audit_events WHERE id = :event_id"),
                        {"event_id": event_id},
                    )
                await transaction.rollback()
        finally:
            await engine.dispose()

    asyncio.run(scenario())


async def test_event_actions_use_the_closed_vocabulary() -> None:
    assert {action.value for action in AuditAction} == {
        "account.create",
        "account.update",
        "account.deactivate",
        "account.reactivate",
        "account.delete",
        "account.password_reset",
        "course.create",
        "course.update",
        "course.delete",
        "batch.import",
        "batch.delete",
        "academic_period.update",
        "whatsapp.pairing",
        "whatsapp.test",
        "whatsapp.remove",
        "report_card.send",
    }
    assert {result.value for result in AuditResult} == {
        "success",
        "failure",
        "uncertain",
    }
    assert {target.value for target in AuditTargetType} == {
        "user",
        "course",
        "batch",
        "report_card",
        "academic_period",
        "whatsapp_account",
    }
