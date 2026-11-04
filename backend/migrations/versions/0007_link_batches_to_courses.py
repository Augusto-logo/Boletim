"""Replace batch course text with a canonical course foreign key.

Revision ID: 0007_link_batches_to_courses
Revises: 0006_assign_courses
Create Date: 2026-11-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_link_batches_to_courses"
down_revision: str | None = "0006_assign_courses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_report_card_batch_course_class", table_name="report_card_batches")
    with op.batch_alter_table("report_card_batches") as batch_table:
        batch_table.add_column(sa.Column("course_id", sa.Integer()))
        batch_table.create_foreign_key(
            "fk_report_card_batches_course_id_courses",
            "courses",
            ["course_id"],
            ["id"],
            ondelete="CASCADE",
        )

    connection = op.get_bind()
    batches = connection.execute(
        sa.text("SELECT id, course FROM report_card_batches")
    ).mappings()
    course_ids: dict[str, int] = {}
    for batch in batches:
        name = " ".join(batch["course"].split())
        normalized = name.casefold()
        if normalized not in course_ids:
            existing_id = connection.execute(
                sa.text("SELECT id FROM courses WHERE normalized_name = :name"),
                {"name": normalized},
            ).scalar_one_or_none()
            if existing_id is None:
                existing_id = connection.execute(
                    sa.text(
                        "INSERT INTO courses (name, normalized_name) "
                        "VALUES (:name, :normalized_name) RETURNING id"
                    ),
                    {"name": name, "normalized_name": normalized},
                ).scalar_one()
            course_ids[normalized] = existing_id
        connection.execute(
            sa.text(
                "UPDATE report_card_batches SET course_id = :course_id WHERE id = :id"
            ),
            {"course_id": course_ids[normalized], "id": batch["id"]},
        )

    with op.batch_alter_table("report_card_batches") as batch_table:
        batch_table.alter_column(
            "course_id", existing_type=sa.Integer(), nullable=False
        )
        batch_table.drop_constraint(
            "uq_report_card_batch_academic_period", type_="unique"
        )
        batch_table.create_unique_constraint(
            "uq_report_card_batch_academic_period",
            ["course_id", "class_name", "academic_year", "academic_term"],
        )
        batch_table.drop_column("course")

    op.create_index(
        "ix_report_card_batch_course_class",
        "report_card_batches",
        ["course_id", "class_name"],
    )


def downgrade() -> None:
    op.drop_index("ix_report_card_batch_course_class", table_name="report_card_batches")
    with op.batch_alter_table("report_card_batches") as batch_table:
        batch_table.add_column(sa.Column("course", sa.String(length=255)))

    connection = op.get_bind()
    connection.execute(
        sa.text(
            "UPDATE report_card_batches SET course = "
            "(SELECT name FROM courses "
            "WHERE courses.id = report_card_batches.course_id)"
        )
    )

    with op.batch_alter_table("report_card_batches") as batch_table:
        batch_table.drop_constraint(
            "uq_report_card_batch_academic_period", type_="unique"
        )
        batch_table.create_unique_constraint(
            "uq_report_card_batch_academic_period",
            ["course", "class_name", "academic_year", "academic_term"],
        )
        batch_table.drop_constraint(
            "fk_report_card_batches_course_id_courses", type_="foreignkey"
        )
        batch_table.drop_column("course_id")
    op.create_index(
        "ix_report_card_batch_course_class",
        "report_card_batches",
        ["course", "class_name"],
    )
