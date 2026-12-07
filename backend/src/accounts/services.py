"""Application operations for local users and authentication."""

import hashlib
import hmac
import uuid
from datetime import UTC, datetime, timedelta
from math import ceil
from typing import Any, cast

from sqlalchemy import and_, delete, func, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.config import (
    LOGIN_ATTEMPT_WINDOW_SECONDS,
    LOGIN_LOCKOUT_SECONDS,
    LOGIN_MAX_FAILED_ATTEMPTS,
    SESSION_IDLE_TIMEOUT_SECONDS,
    SESSION_MAX_AGE_SECONDS,
)
from accounts.models import (
    AccountRole,
    AuthLoginThrottle,
    AuthLoginThrottleBlockedUntil,
    AuthLoginThrottleKeyHash,
    AuthLoginThrottleUsernameHash,
    AuthLoginThrottleWindowStartedAt,
    AuthSession,
    AuthSessionId,
    AuthSessionRefreshTokenHash,
    AuthSessionRevokedAt,
    AuthSessionUserId,
    User,
    UserCourseAssignment,
)
from accounts.schemas import ProfileUpdate, UserCreate, UserUpdate
from accounts.security import (
    create_refresh_token,
    get_token_secret,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from courses.models import Course


class UsernameAlreadyExists(Exception):
    """Raised when a username is already assigned to another user."""


class UserNotFound(Exception):
    """Raised when a requested user does not exist."""


class InvalidCredentials(Exception):
    """Raised when the username/password pair is invalid."""


class SuperUserImmutable(Exception):
    """Raised when a protected super-user field is being changed."""


class UserDeletionForbidden(Exception):
    """Raised when a user is not allowed to delete an account."""


class InvalidCourseAssignment(Exception):
    """Raised when assignments do not reference valid Professor courses."""


class InvalidSession(Exception):
    """Raised when a refresh token does not identify an active session."""


class InitialPasswordAlreadySet(Exception):
    """Raised when an account no longer needs to set its initial password."""


class CurrentPasswordInvalid(Exception):
    """Raised when the supplied current password does not match."""


async def create_auth_session(
    session: AsyncSession, user: User, remember_me: bool
) -> tuple[AuthSession, str]:
    if user.id is None:
        raise RuntimeError("User record has no ID")
    now = datetime.now(UTC)
    refresh_token = create_refresh_token()
    auth_session = AuthSession(
        id=str(uuid.uuid4()),
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(refresh_token),
        created_at=now,
        expires_at=now + timedelta(seconds=SESSION_MAX_AGE_SECONDS),
        last_activity_at=now,
        remember_me=remember_me,
    )
    session.add(auth_session)
    await session.commit()
    return auth_session, refresh_token


async def rotate_auth_session(
    session: AsyncSession, refresh_token: str
) -> tuple[AuthSession, User, str]:
    auth_session = await session.scalar(
        select(AuthSession)
        .where(AuthSessionRefreshTokenHash == hash_refresh_token(refresh_token))
        .with_for_update()
    )
    now = datetime.now(UTC)
    if auth_session is None:
        raise InvalidSession
    if (
        auth_session.revoked_at is not None
        or _as_utc(auth_session.expires_at) <= now
        or _as_utc(auth_session.last_activity_at)
        + timedelta(seconds=SESSION_IDLE_TIMEOUT_SECONDS)
        <= now
    ):
        if auth_session.revoked_at is None:
            auth_session.revoked_at = now
            await session.commit()
        raise InvalidSession
    user = await session.get(User, auth_session.user_id)
    if user is None or user.is_deleted:
        auth_session.revoked_at = now
        await session.commit()
        raise InvalidSession
    next_token = create_refresh_token()
    auth_session.refresh_token_hash = hash_refresh_token(next_token)
    await session.commit()
    return auth_session, user, next_token


async def revoke_auth_session(session: AsyncSession, refresh_token: str) -> None:
    auth_session = await session.scalar(
        select(AuthSession).where(
            AuthSessionRefreshTokenHash == hash_refresh_token(refresh_token)
        )
    )
    if auth_session is not None and auth_session.revoked_at is None:
        auth_session.revoked_at = datetime.now(UTC)
        await session.commit()


async def get_active_auth_session(
    session: AsyncSession, session_id: str, user_id: int
) -> AuthSession | None:
    auth_session = await session.get(AuthSession, session_id)
    now = datetime.now(UTC)
    if (
        auth_session is None
        or auth_session.user_id != user_id
        or auth_session.revoked_at is not None
        or _as_utc(auth_session.expires_at) <= now
        or _as_utc(auth_session.last_activity_at)
        + timedelta(seconds=SESSION_IDLE_TIMEOUT_SECONDS)
        <= now
    ):
        return None
    return auth_session


async def record_auth_session_activity(session: AsyncSession, session_id: str) -> None:
    """Advance a live session's activity after a successful product request."""
    now = datetime.now(UTC)
    auth_session = await session.scalar(
        select(AuthSession).where(AuthSessionId == session_id).with_for_update()
    )
    if (
        auth_session is None
        or auth_session.revoked_at is not None
        or _as_utc(auth_session.expires_at) <= now
        or _as_utc(auth_session.last_activity_at) >= now
    ):
        return
    auth_session.last_activity_at = now
    await session.commit()


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    await _validate_course_assignments(session, data.role.value, data.course_ids)
    user = User(
        name=data.name,
        username=data.username.strip(),
        password_hash=hash_password(data.password),
        role=data.role.value,
        phone_number=data.phone_number,
    )
    try:
        session.add(user)
        await session.flush()
        if user.id is None:
            raise RuntimeError("User record was not assigned an ID")
        session.add_all(
            UserCourseAssignment(user_id=user.id, course_id=course_id)
            for course_id in sorted(set(data.course_ids))
        )
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
    await session.refresh(user)
    return user


async def list_users(
    session: AsyncSession, include_deleted: bool = False
) -> list[User]:
    query = select(User).order_by("id")
    if not include_deleted:
        query = query.where(text("is_deleted = false"))
    result: Any = await session.scalars(query)
    return list(result)


async def get_user(session: AsyncSession, user_id: int) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise UserNotFound
    return user


async def update_user(session: AsyncSession, user: User, data: UserUpdate) -> User:
    assignment_model = cast(Any, UserCourseAssignment)
    changes = data.model_dump(exclude_unset=True)
    if user.is_super_user and not set(changes).issubset(
        {"name", "password", "phone_number"}
    ):
        raise SuperUserImmutable
    requested_course_ids = changes.pop("course_ids", None)
    previous_role = user.role
    resulting_role = changes.get("role", user.role)
    if isinstance(resulting_role, AccountRole):
        resulting_role = resulting_role.value
    if requested_course_ids is not None:
        await _validate_course_assignments(
            session, resulting_role, requested_course_ids
        )
    if "username" in changes:
        user.username = changes["username"]
    if "name" in changes:
        user.name = changes["name"]
    if "password" in changes:
        user.password_hash = hash_password(changes["password"])
        if not user.is_super_user:
            user.is_first_password_changed = False
    if "role" in changes:
        user.role = changes["role"].value
    if "phone_number" in changes:
        user.phone_number = changes["phone_number"]
    try:
        if "password" in changes and user.id is not None:
            await session.execute(
                update(AuthSession)
                .where(
                    AuthSessionUserId == user.id,
                    AuthSessionRevokedAt.is_(None),
                )
                .values(revoked_at=datetime.now(UTC))
            )
            await clear_login_throttles_for_username(session, user.username)
        if resulting_role != "professor" and previous_role == "professor":
            await session.execute(
                delete(assignment_model).where(assignment_model.user_id == user.id)
            )
        if requested_course_ids is not None:
            await session.execute(
                delete(assignment_model).where(assignment_model.user_id == user.id)
            )
            if user.id is None:
                raise RuntimeError("User record has no ID")
            session.add_all(
                UserCourseAssignment(user_id=user.id, course_id=course_id)
                for course_id in sorted(set(requested_course_ids))
            )
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
    await session.refresh(user)
    return user


async def deactivate_user(session: AsyncSession, user: User, actor: User) -> User:
    if user.is_super_user or user.id == actor.id:
        raise UserDeletionForbidden
    user.is_deleted = True
    await session.commit()
    await session.refresh(user)
    return user


async def permanently_delete_user(
    session: AsyncSession, user: User, actor: User
) -> None:
    if user.is_super_user or user.id == actor.id:
        raise UserDeletionForbidden
    await session.delete(user)
    await session.commit()


async def update_profile(
    session: AsyncSession, user: User, data: ProfileUpdate
) -> User:
    changes = data.model_dump(exclude_unset=True)
    if user.is_super_user and "username" in changes:
        raise SuperUserImmutable
    if "name" in changes:
        user.name = changes["name"]
    if "username" in changes:
        user.username = changes["username"]
    if "phone_number" in changes:
        user.phone_number = changes["phone_number"]
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
    await session.refresh(user)
    return user


async def set_initial_password(
    session: AsyncSession, user: User, password: str
) -> User:
    if user.is_super_user or user.is_first_password_changed:
        raise InitialPasswordAlreadySet
    user.password_hash = hash_password(password)
    user.is_first_password_changed = True
    await clear_login_throttles_for_username(session, user.username)
    await session.commit()
    await session.refresh(user)
    return user


async def change_password(
    session: AsyncSession,
    user: User,
    current_password: str,
    new_password: str,
) -> User:
    if not verify_password(current_password, user.password_hash):
        raise CurrentPasswordInvalid
    user.password_hash = hash_password(new_password)
    await clear_login_throttles_for_username(session, user.username)
    await session.commit()
    await session.refresh(user)
    return user


async def reactivate_user(session: AsyncSession, user: User) -> User:
    user.is_deleted = False
    await session.commit()
    await session.refresh(user)
    return user


def normalize_login_username(username: str) -> str:
    """Normalize usernames the same way as login lookup."""
    return username.strip().lower()


def login_throttle_key(username: str, client_ip: str) -> str:
    """Return a stable hash without retaining the username or client IP."""
    normalized = normalize_login_username(username)
    return hmac.new(
        get_token_secret().encode(),
        f"{normalized}\0{client_ip}".encode(),
        hashlib.sha256,
    ).hexdigest()


def login_throttle_username_hash(username: str) -> str:
    """Hash a normalized username so throttles can be discarded by account."""
    normalized = normalize_login_username(username)
    return hmac.new(
        get_token_secret().encode(),
        normalized.encode(),
        hashlib.sha256,
    ).hexdigest()


async def login_throttle_remaining_seconds(
    session: AsyncSession, key_hash: str, now: datetime | None = None
) -> int:
    """Return the remaining lockout time for one username/IP pair."""
    current = now or datetime.now(UTC)
    expired_window = and_(
        AuthLoginThrottleBlockedUntil.is_(None),
        AuthLoginThrottleWindowStartedAt
        <= current - timedelta(seconds=LOGIN_ATTEMPT_WINDOW_SECONDS),
    )
    expired_block = and_(
        AuthLoginThrottleBlockedUntil.is_not(None),
        AuthLoginThrottleBlockedUntil <= current,
    )
    await session.execute(
        delete(AuthLoginThrottle).where(or_(expired_window, expired_block))
    )
    await session.commit()
    throttle = await session.scalar(
        select(AuthLoginThrottle)
        .where(AuthLoginThrottleKeyHash == key_hash)
        .with_for_update()
    )
    if throttle is None or throttle.blocked_until is None:
        return 0
    remaining = (_as_utc(throttle.blocked_until) - current).total_seconds()
    return max(0, ceil(remaining))


async def record_failed_login(
    session: AsyncSession,
    key_hash: str,
    username_hash: str,
    now: datetime | None = None,
) -> None:
    """Count a failed login and start a fixed cooldown at the configured limit."""
    current = now or datetime.now(UTC)
    throttle = await session.scalar(
        select(AuthLoginThrottle)
        .where(AuthLoginThrottleKeyHash == key_hash)
        .with_for_update()
    )
    if throttle is not None and throttle.blocked_until is not None:
        if _as_utc(throttle.blocked_until) > current:
            return
        throttle.blocked_until = None
        throttle.failed_attempts = 0
        throttle.window_started_at = current

    if throttle is None:
        throttle = AuthLoginThrottle(
            key_hash=key_hash,
            username_hash=username_hash,
            failed_attempts=0,
            window_started_at=current,
        )
        session.add(throttle)
        try:
            await session.flush()
        except IntegrityError:
            await session.rollback()
            throttle = await session.scalar(
                select(AuthLoginThrottle)
                .where(AuthLoginThrottleKeyHash == key_hash)
                .with_for_update()
            )
            if throttle is None:
                raise

    if current - _as_utc(throttle.window_started_at) >= timedelta(
        seconds=LOGIN_ATTEMPT_WINDOW_SECONDS
    ):
        throttle.failed_attempts = 0
        throttle.window_started_at = current
    throttle.failed_attempts += 1
    if throttle.failed_attempts >= LOGIN_MAX_FAILED_ATTEMPTS:
        throttle.blocked_until = current + timedelta(seconds=LOGIN_LOCKOUT_SECONDS)
    await session.commit()


async def clear_login_throttle(session: AsyncSession, key_hash: str) -> None:
    """Clear failed-login state after a valid credential pair."""
    await session.execute(
        delete(AuthLoginThrottle).where(AuthLoginThrottleKeyHash == key_hash)
    )
    await session.commit()


async def clear_login_throttles_for_username(
    session: AsyncSession, username: str
) -> None:
    """Discard failed-login state on every IP once the credential is replaced."""
    await session.execute(
        delete(AuthLoginThrottle).where(
            AuthLoginThrottleUsernameHash == login_throttle_username_hash(username)
        )
    )


async def authenticate(session: AsyncSession, username: str, password: str) -> User:
    user = await session.scalar(
        select(User).where(
            func.lower(User.username) == normalize_login_username(username)
        )
    )
    if (
        user is None
        or user.is_deleted
        or not verify_password(password, user.password_hash)
    ):
        raise InvalidCredentials
    return user


async def list_course_ids_for_user(session: AsyncSession, user_id: int) -> list[int]:
    assignment_model = cast(Any, UserCourseAssignment)
    result: Any = await session.scalars(
        select(assignment_model.course_id)
        .where(assignment_model.user_id == user_id)
        .order_by(assignment_model.course_id)
    )
    return list(result)


async def _validate_course_assignments(
    session: AsyncSession, role: str, course_ids: list[int]
) -> None:
    unique_ids = set(course_ids)
    if role != "professor" and unique_ids:
        raise InvalidCourseAssignment("Only Professors can be assigned courses")
    if not unique_ids:
        return
    course_model = cast(Any, Course)
    found_ids: set[int] = set(
        await session.scalars(
            select(course_model.id).where(course_model.id.in_(unique_ids))
        )
    )
    if found_ids != unique_ids:
        raise InvalidCourseAssignment("One or more courses do not exist")
