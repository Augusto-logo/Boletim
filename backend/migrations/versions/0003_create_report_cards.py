"""Create report-card batches, individual reports and current academic period.

Revision ID: 0003_create_report_cards
Revises: 0002_add_user_soft_delete
Create Date: 2026-11-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_create_report_cards"
down_revision: str | None = "0002_add_user_soft_delete"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "report_card_batches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("course", sa.String(length=255), nullable=False),
        sa.Column("class_name", sa.String(length=100), nullable=False),
        sa.Column("academic_year", sa.Integer(), nullable=False),
        sa.Column("academic_term", sa.Integer(), nullable=False),
        sa.CheckConstraint("academic_year > 0", name="ck_report_card_batch_year"),
        sa.CheckConstraint(
            "academic_term IN (1, 2, 3)", name="ck_report_card_batch_term"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "course",
            "class_name",
            "academic_year",
            "academic_term",
            name="uq_report_card_batch_academic_period",
        ),
    )
    op.create_index(
        "ix_report_card_batch_course_class",
        "report_card_batches",
        ["course", "class_name"],
    )

    op.create_table(
        "report_cards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("student_name", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["report_card_batches.id"]),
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
