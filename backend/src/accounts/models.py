"""Persistence models for local user accounts."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Index, String, func, text
from sqlmodel import Field, SQLModel, col


class AccountRole(StrEnum):
    """Roles supported by the first accounts implementation."""

    ADMINISTRATOR = "administrator"
    PROFESSOR = "professor"


class User(SQLModel, table=True):
    """A local account that can authenticate to the API."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('administrator', 'professor')", name="ck_users_role"),
        CheckConstraint(
            "NOT is_super_user OR role = 'administrator'",
            name="ck_super_user_is_administrator",
        ),
        Index("uq_users_username_lower", func.lower(text("username")), unique=True),
        Index(
            "uq_users_single_super_user",
            "is_super_user",
            unique=True,
            postgresql_where=text("is_super_user"),
            sqlite_where=text("is_super_user = 1"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    name: str | None = Field(default=None, sa_type=String(255))
    username: str = Field(sa_type=String(100), min_length=1, max_length=100)
    password_hash: str = Field(sa_type=String(255))
    role: str = Field(sa_type=String(20))
    phone_number: str | None = Field(default=None, sa_type=String(16))
    is_super_user: bool = Field(default=False, nullable=False)
    is_first_password_changed: bool = Field(default=False, nullable=False)
    is_deleted: bool = Field(default=False, nullable=False)

    @property
    def must_change_password(self) -> bool:
        return not self.is_super_user and not self.is_first_password_changed


class UserCourseAssignment(SQLModel, table=True):
    """A course assigned to a Professor by an Administrator."""

    __tablename__ = "user_course_assignments"
    __table_args__ = (Index("ix_user_course_assignments_course_id", "course_id"),)

    user_id: int = Field(foreign_key="users.id", primary_key=True, ondelete="CASCADE")
    course_id: int = Field(
        foreign_key="courses.id", primary_key=True, ondelete="CASCADE"
    )


class AuthSession(SQLModel, table=True):
    """A revocable browser session used to rotate access tokens."""

    __tablename__ = "auth_sessions"

    id: str = Field(primary_key=True, max_length=36)
    user_id: int = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    refresh_token_hash: str = Field(sa_type=String(64), unique=True)
    created_at: datetime = Field(sa_type=DateTime(timezone=True), nullable=False)
    expires_at: datetime = Field(
        sa_type=DateTime(timezone=True), nullable=False, index=True
    )
    last_activity_at: datetime = Field(
        sa_type=DateTime(timezone=True), nullable=False, index=True
    )
    revoked_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    remember_me: bool = Field(default=False, nullable=False)


class AuthLoginThrottle(SQLModel, table=True):
    """Temporary failed-login counters keyed by a hashed username/IP pair."""

    __tablename__ = "auth_login_throttles"
    __table_args__ = (
        Index("ix_auth_login_throttles_username_hash", "username_hash"),
        Index("ix_auth_login_throttles_window_started_at", "window_started_at"),
        Index("ix_auth_login_throttles_blocked_until", "blocked_until"),
    )

    key_hash: str = Field(primary_key=True, max_length=64)
    username_hash: str = Field(max_length=64)
    failed_attempts: int = Field(nullable=False)
    window_started_at: datetime = Field(sa_type=DateTime(timezone=True), nullable=False)
    blocked_until: datetime | None = Field(
        default=None, sa_type=DateTime(timezone=True)
    )


# SQLModel widens optional columns to their full union type; `col` restores the
# SQL expression type so query comparisons type-check under strict Mypy.
AuthSessionId = col(AuthSession.id)
AuthSessionRefreshTokenHash = col(AuthSession.refresh_token_hash)
AuthSessionUserId = col(AuthSession.user_id)
AuthSessionRevokedAt = col(AuthSession.revoked_at)
AuthLoginThrottleBlockedUntil = col(AuthLoginThrottle.blocked_until)
AuthLoginThrottleKeyHash = col(AuthLoginThrottle.key_hash)
AuthLoginThrottleUsernameHash = col(AuthLoginThrottle.username_hash)
AuthLoginThrottleWindowStartedAt = col(AuthLoginThrottle.window_started_at)
