"""Disambiguate report-card display names without case sensitivity.

Revision ID: 0012_casefold_display_names
Revises: 0011_auth_activity
Create Date: 2026-11-04
"""

from collections import defaultdict
from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0012_casefold_display_names"
down_revision: str | None = "0011_auth_activity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

report_cards = sa.table(
    "report_cards",
    sa.column("id", sa.Integer()),
    sa.column("batch_id", sa.Integer()),
    sa.column("student_name", sa.String()),
    sa.column("display_name", sa.String()),
)


def _display_names(names: list[str], *, ignore_case: bool) -> list[str]:
    keys = [" ".join(name.split()) for name in names] if ignore_case else names
    if ignore_case:
        keys = [key.casefold() for key in keys]

    totals: dict[str, int] = defaultdict(int)
    for key in keys:
        totals[key] += 1

    occurrences: dict[str, int] = defaultdict(int)
    duplicate_names: list[str | None] = []
    reserved: set[str] = set()
    normalize_unique = str.casefold if ignore_case else str
    for name, key in zip(names, keys, strict=True):
        if totals[key] == 1:
            duplicate_names.append(None)
            continue
        occurrences[key] += 1
        candidate = f"{name} ({occurrences[key]})"
        duplicate_names.append(candidate)
        reserved.add(normalize_unique(candidate))

    used: set[str] = set()
    names_out: list[str] = []
    for name, duplicate_name in zip(names, duplicate_names, strict=True):
        if duplicate_name is not None:
            candidate = duplicate_name
        else:
            candidate = name
            suffix = 1
            unique_key = normalize_unique(candidate)
            while unique_key in reserved or unique_key in used:
                candidate = f"{name} ({suffix})"
                unique_key = normalize_unique(candidate)
                suffix += 1
        used.add(normalize_unique(candidate))
        names_out.append(candidate)
    return names_out


def _rewrite_batch_names(*, ignore_case: bool) -> None:
    connection = op.get_bind()
    rows = (
        connection.execute(
            sa.select(
                report_cards.c.id,
                report_cards.c.batch_id,
                report_cards.c.student_name,
            ).order_by(report_cards.c.batch_id, report_cards.c.id)
        )
        .mappings()
        .all()
    )
    batches = defaultdict(list)
    for row in rows:
        batches[row["batch_id"]].append(row)

    temporary_prefix = f"__display_name_migration_{uuid4().hex}_"
    for batch_rows in batches.values():
        for row in batch_rows:
            connection.execute(
                sa.update(report_cards)
                .where(report_cards.c.id == row["id"])
                .values(display_name=f"{temporary_prefix}{row['id']}")
            )

        names = [row["student_name"] for row in batch_rows]
        display_names = _display_names(names, ignore_case=ignore_case)
        for row, display_name in zip(batch_rows, display_names, strict=True):
            connection.execute(
                sa.update(report_cards)
                .where(report_cards.c.id == row["id"])
                .values(display_name=display_name)
            )


def upgrade() -> None:
    _rewrite_batch_names(ignore_case=True)


def downgrade() -> None:
    _rewrite_batch_names(ignore_case=False)
