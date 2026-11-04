"""Require non-super-users to set their initial password.

Revision ID: 0010_require_initial_password
Revises: 0009_add_auth_sessions
Create Date: 2026-11-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_require_initial_password"
down_revision: str | None = "0009_add_auth_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_first_password_changed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.execute(
        sa.text(
            "UPDATE users SET is_first_password_changed = TRUE "
            "WHERE is_super_user = TRUE"
        )
    )
    op.alter_column("users", "is_first_password_changed", server_default=None)


def downgrade() -> None:
    op.drop_column("users", "is_first_password_changed")
