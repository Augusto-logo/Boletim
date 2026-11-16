"""Key login throttles by username so credential changes can discard them.

Revision ID: 0013_login_throttle_username
Revises: 0012_casefold_display_names
Create Date: 2026-11-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013_login_throttle_username"
down_revision: str | None = "0012_casefold_display_names"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # The existing rows are keyed by a username/IP hash that cannot be mapped
    # back to a username, and the throttle state is transient by design.
    op.execute(sa.text("DELETE FROM auth_login_throttles"))
    op.add_column(
        "auth_login_throttles",
        sa.Column("username_hash", sa.String(length=64), nullable=False),
    )
    op.create_index(
        "ix_auth_login_throttles_username_hash",
        "auth_login_throttles",
        ["username_hash"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_auth_login_throttles_username_hash",
        table_name="auth_login_throttles",
    )
    op.drop_column("auth_login_throttles", "username_hash")
