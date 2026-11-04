"""Add Professor-to-Course assignments.

Revision ID: 0006_assign_courses
Revises: 0005_create_courses
Create Date: 2026-11-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_assign_courses"
down_revision: str | None = "0005_create_courses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_course_assignments",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "course_id"),
    )
    op.create_index(
        "ix_user_course_assignments_course_id",
        "user_course_assignments",
        ["course_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_user_course_assignments_course_id", table_name="user_course_assignments"
    )
    op.drop_table("user_course_assignments")
