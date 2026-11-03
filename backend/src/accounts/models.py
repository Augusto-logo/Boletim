"""Persistence models for local user accounts."""

from enum import StrEnum

from sqlalchemy import CheckConstraint, Index, String, func, text
from sqlmodel import Field, SQLModel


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
    username: str = Field(sa_type=String(100), min_length=1, max_length=100)
    password_hash: str = Field(sa_type=String(255))
    role: str = Field(sa_type=String(20))
    phone_number: str | None = Field(default=None, sa_type=String(16))
    is_super_user: bool = Field(default=False, nullable=False)
    is_deleted: bool = Field(default=False, nullable=False)
