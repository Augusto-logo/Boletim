"""Data structures exchanged with the audit service."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class AuditActor:
    """Snapshot of the authenticated actor at the moment of the action."""

    user_id: int | None
    username: str
    display_name: str | None


class AuditOption(BaseModel):
    """One allowed filter value with its human-readable label."""

    value: str
    label: str


class AuditOptionsResponse(BaseModel):
    """Closed vocabularies used by the audit query filters."""

    actions: list[AuditOption]
    results: list[AuditOption]
    target_types: list[AuditOption]


class AuditEventResponse(BaseModel):
    """One immutable audit event exposed in the read-only API."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    occurred_at: datetime
    actor_user_id: int | None
    actor_username: str
    actor_display_name: str | None
    action: str
    target_type: str
    target_id: str | None
    target_label: str
    result: str
    metadata: dict[str, Any] = Field(validation_alias="event_metadata")


class AuditEventPage(BaseModel):
    """One page of audit events ordered from the most recent."""

    items: list[AuditEventResponse]
    page: int
    page_size: int
    total: int
    pages: int
