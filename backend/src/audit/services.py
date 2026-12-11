"""Recording, masking, and sanitization for the append-only audit trail."""

import logging
from collections.abc import Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import User
from audit.config import AuditAction, AuditResult, AuditTargetType
from audit.models import AuditEvent
from audit.schemas import AuditActor

logger = logging.getLogger(__name__)

_SENSITIVE_KEY_PARTS = frozenset(
    {
        "authorization",
        "content",
        "password",
        "pdf_bytes",
        "senha",
        "secret",
        "stack_trace",
        "token",
        "traceback",
    }
)
_PHONE_KEYS = frozenset({"phone", "phone_number", "telefone", "telefone_completo"})


def actor_from_user(user: User) -> AuditActor:
    """Take an actor snapshot before any account may be removed."""
    return AuditActor(
        user_id=user.id,
        username=user.username,
        display_name=user.name,
    )


def mask_phone(phone: str) -> str:
    """Preserve country, area code, and last four digits of a phone number."""
    digits = "".join(character for character in phone if character.isdigit())
    if len(digits) < 8:
        return "*" * len(digits)
    return f"{digits[:4]}{'*' * (len(digits) - 8)}{digits[-4:]}"


def sanitize_metadata(value: Any) -> Any:
    """Drop forbidden fields and mask any phone kept in auxiliary metadata."""
    if isinstance(value, Mapping):
        sanitized: dict[str, Any] = {}
        for raw_key, raw_value in value.items():
            key = str(raw_key)
            normalized_key = key.casefold()
            if any(part in normalized_key for part in _SENSITIVE_KEY_PARTS):
                continue
            if (
                normalized_key in _PHONE_KEYS
                and isinstance(raw_value, str)
                and "*" not in raw_value
            ):
                sanitized[key] = mask_phone(raw_value)
            else:
                sanitized[key] = sanitize_metadata(raw_value)
        return sanitized
    if isinstance(value, (list, tuple, set)):
        return [sanitize_metadata(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


async def record_event(
    session: AsyncSession,
    *,
    actor: User | AuditActor,
    action: AuditAction,
    target_type: AuditTargetType,
    target_label: str,
    result: AuditResult = AuditResult.SUCCESS,
    target_id: int | str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> AuditEvent:
    """Add an event to the current transaction without committing it."""
    snapshot = actor_from_user(actor) if isinstance(actor, User) else actor
    event = AuditEvent(
        actor_user_id=snapshot.user_id,
        actor_username=snapshot.username,
        actor_display_name=snapshot.display_name,
        action=action.value,
        target_type=target_type.value,
        target_id=str(target_id) if target_id is not None else None,
        target_label=target_label[:255],
        result=result.value,
        event_metadata=sanitize_metadata(dict(metadata or {})),
    )
    session.add(event)
    await session.flush()
    return event


async def record_event_safely(
    session: AsyncSession,
    *,
    actor: User | AuditActor,
    action: AuditAction,
    target_type: AuditTargetType,
    target_label: str,
    result: AuditResult = AuditResult.SUCCESS,
    target_id: int | str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> None:
    """Record and commit a standalone event without masking the original outcome."""
    try:
        await record_event(
            session,
            actor=actor,
            action=action,
            target_type=target_type,
            target_label=target_label,
            result=result,
            target_id=target_id,
            metadata=metadata,
        )
        await session.commit()
    except Exception:
        await session.rollback()
        logger.exception("Could not record audit event %s", action.value)


async def record_failure(
    session: AsyncSession,
    *,
    actor: User | AuditActor,
    action: AuditAction,
    target_type: AuditTargetType,
    target_label: str,
    target_id: int | str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> None:
    """Record a failed management attempt in its own transaction."""
    await record_event_safely(
        session,
        actor=actor,
        action=action,
        target_type=target_type,
        target_label=target_label,
        result=AuditResult.FAILURE,
        target_id=target_id,
        metadata=metadata,
    )
