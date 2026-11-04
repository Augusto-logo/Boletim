"""Add an optional display name to user profiles.

Revision ID: 0008_add_user_name
Revises: 0007_link_batches_to_courses
Create Date: 2026-11-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_add_user_name"
down_revision: str | None = "0007_link_batches_to_courses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("name", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "name")
