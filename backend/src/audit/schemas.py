"""Data structures exchanged with the audit service."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AuditActor:
    """Snapshot of the authenticated actor at the moment of the action."""

    user_id: int | None
    username: str
    display_name: str | None
