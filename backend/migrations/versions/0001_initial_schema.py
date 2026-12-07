"""Initial schema with a single Superusuário and Usuários.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_super_user", sa.Boolean(), nullable=False),
        sa.Column("is_first_password_changed", sa.Boolean(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_users_username_lower",
        "users",
        [sa.text("lower(username)")],
        unique=True,
    )
    op.create_index(
        "uq_users_single_super_user",
        "users",
        ["is_super_user"],
        unique=True,
        postgresql_where=sa.text("is_super_user"),
        sqlite_where=sa.text("is_super_user = 1"),
    )

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("refresh_token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("remember_me", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("refresh_token_hash"),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])
    op.create_index(
        "ix_auth_sessions_last_activity_at",
        "auth_sessions",
        ["last_activity_at"],
    )

    op.create_table(
        "auth_login_throttles",
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("username_hash", sa.String(length=64), nullable=False),
        sa.Column("failed_attempts", sa.Integer(), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("key_hash"),
    )
    op.create_index(
        "ix_auth_login_throttles_username_hash",
        "auth_login_throttles",
        ["username_hash"],
    )
    op.create_index(
        "ix_auth_login_throttles_window_started_at",
        "auth_login_throttles",
        ["window_started_at"],
    )
    op.create_index(
        "ix_auth_login_throttles_blocked_until",
        "auth_login_throttles",
        ["blocked_until"],
    )

    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("normalized_name"),
    )

    op.create_table(
        "report_card_batches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("class_name", sa.String(length=100), nullable=False),
        sa.Column("academic_year", sa.Integer(), nullable=False),
        sa.Column("academic_term", sa.Integer(), nullable=False),
        sa.CheckConstraint("academic_year > 0", name="ck_report_card_batch_year"),
        sa.CheckConstraint(
            "academic_term IN (1, 2, 3)", name="ck_report_card_batch_term"
        ),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "course_id",
            "class_name",
            "academic_year",
            "academic_term",
            name="uq_report_card_batch_academic_period",
        ),
    )
    op.create_index(
        "ix_report_card_batch_course_class",
        "report_card_batches",
        ["course_id", "class_name"],
    )

    op.create_table(
        "report_cards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("student_name", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.ForeignKeyConstraint(
            ["batch_id"], ["report_card_batches.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "batch_id", "display_name", name="uq_report_card_batch_display_name"
        ),
        sa.UniqueConstraint("storage_key", name="uq_report_card_storage_key"),
    )

    op.create_table(
        "current_academic_period",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("academic_year", sa.Integer(), nullable=False),
        sa.Column("academic_term", sa.Integer(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_current_academic_period_singleton"),
        sa.CheckConstraint("academic_year > 0", name="ck_current_academic_period_year"),
        sa.CheckConstraint(
            "academic_term IN (1, 2, 3)",
            name="ck_current_academic_period_term",
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("current_academic_period")
    op.drop_table("report_cards")
    op.drop_index("ix_report_card_batch_course_class", table_name="report_card_batches")
    op.drop_table("report_card_batches")
    op.drop_table("courses")
    op.drop_index(
        "ix_auth_login_throttles_blocked_until", table_name="auth_login_throttles"
    )
    op.drop_index(
        "ix_auth_login_throttles_window_started_at", table_name="auth_login_throttles"
    )
    op.drop_index(
        "ix_auth_login_throttles_username_hash", table_name="auth_login_throttles"
    )
    op.drop_table("auth_login_throttles")
    op.drop_index("ix_auth_sessions_last_activity_at", table_name="auth_sessions")
    op.drop_index("ix_auth_sessions_expires_at", table_name="auth_sessions")
    op.drop_index("ix_auth_sessions_user_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_index("uq_users_single_super_user", table_name="users")
    op.drop_index("uq_users_username_lower", table_name="users")
    op.drop_table("users")
