"""Create local users table.

Revision ID: 0001_create_users
Revises:
Create Date: 2026-11-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_create_users"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("is_super_user", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "role IN ('administrator', 'professor')", name="ck_users_role"
        ),
        sa.CheckConstraint(
            "NOT is_super_user OR role = 'administrator'",
            name="ck_super_user_is_administrator",
        ),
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


def downgrade() -> None:
    op.drop_index("uq_users_single_super_user", table_name="users")
    op.drop_index("uq_users_username_lower", table_name="users")
    op.drop_table("users")
