"""Persistence model for the append-only audit trail."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

AUDIT_METADATA_TYPE = JSON().with_variant(JSONB(), "postgresql")
AUDIT_ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class AuditEvent(SQLModel, table=True):
    """One immutable business event with actor, target, and sanitized metadata."""

    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint(
            "result IN ('success', 'failure', 'uncertain')",
            name="ck_audit_events_result",
        ),
        Index("ix_audit_events_occurred_at", text("occurred_at DESC")),
        Index(
            "ix_audit_events_action_occurred_at",
            "action",
            text("occurred_at DESC"),
        ),
        Index(
            "ix_audit_events_result_occurred_at",
            "result",
            text("occurred_at DESC"),
        ),
        Index(
            "ix_audit_events_actor_occurred_at",
            "actor_user_id",
            text("occurred_at DESC"),
        ),
        Index(
            "ix_audit_events_target",
            "target_type",
            "target_id",
        ),
    )

    id: int | None = Field(
        default=None,
        sa_column=Column(
            "id",
            AUDIT_ID_TYPE,
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
    )
    occurred_at: datetime | None = Field(
        default=None,
        sa_column=Column(
            "occurred_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
        ),
    )
    actor_user_id: int | None = Field(
        default=None,
        sa_column=Column("actor_user_id", Integer, nullable=True),
    )
    actor_username: str = Field(
        sa_column=Column("actor_username", String(100), nullable=False)
    )
    actor_display_name: str | None = Field(
        default=None,
        sa_column=Column("actor_display_name", String(255), nullable=True),
    )
    action: str = Field(sa_column=Column("action", String(64), nullable=False))
    target_type: str = Field(
        sa_column=Column("target_type", String(32), nullable=False)
    )
    target_id: str | None = Field(
        default=None,
        sa_column=Column("target_id", String(64), nullable=True),
    )
    target_label: str = Field(
        sa_column=Column("target_label", String(255), nullable=False)
    )
    result: str = Field(sa_column=Column("result", String(16), nullable=False))
    event_metadata: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(
            "metadata",
            AUDIT_METADATA_TYPE,
            nullable=False,
            server_default=text("'{}'"),
        ),
    )
