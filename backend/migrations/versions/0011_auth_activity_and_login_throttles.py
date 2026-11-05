"""Track session activity and temporary failed-login throttles.

Revision ID: 0011_auth_activity
Revises: 0010_require_initial_password
Create Date: 2026-11-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_auth_activity"
down_revision: str | None = "0010_require_initial_password"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "auth_sessions",
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(sa.text("UPDATE auth_sessions SET last_activity_at = created_at"))
    op.alter_column("auth_sessions", "last_activity_at", nullable=False)
    op.create_index(
        "ix_auth_sessions_last_activity_at",
        "auth_sessions",
        ["last_activity_at"],
    )
    op.create_table(
        "auth_login_throttles",
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("failed_attempts", sa.Integer(), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("key_hash"),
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


def downgrade() -> None:
    op.drop_index(
        "ix_auth_login_throttles_blocked_until",
        table_name="auth_login_throttles",
    )
    op.drop_index(
        "ix_auth_login_throttles_window_started_at",
        table_name="auth_login_throttles",
    )
    op.drop_table("auth_login_throttles")
    op.drop_index("ix_auth_sessions_last_activity_at", table_name="auth_sessions")
    op.drop_column("auth_sessions", "last_activity_at")
