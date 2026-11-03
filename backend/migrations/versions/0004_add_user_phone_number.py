"""Add an optional WhatsApp phone number to user profiles.

Revision ID: 0004_add_user_phone_number
Revises: 0003_create_report_cards
Create Date: 2026-11-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_add_user_phone_number"
down_revision: str | None = "0003_create_report_cards"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("phone_number", sa.String(length=16)))


def downgrade() -> None:
    op.drop_column("users", "phone_number")
