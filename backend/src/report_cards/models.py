"""Persistence models for report-card batches and individual reports."""

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint
from sqlmodel import Field, SQLModel


class ReportCardBatch(SQLModel, table=True):
    """A single imported PDF batch for one academic course/class/period."""

    __tablename__ = "report_card_batches"
    __table_args__ = (
        CheckConstraint("academic_year > 0", name="ck_report_card_batch_year"),
        CheckConstraint("academic_term IN (1, 2, 3)", name="ck_report_card_batch_term"),
        UniqueConstraint(
            "course_id",
            "class_name",
            "academic_year",
            "academic_term",
            name="uq_report_card_batch_academic_period",
        ),
        Index("ix_report_card_batch_course_class", "course_id", "class_name"),
    )

    id: int | None = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="courses.id", ondelete="CASCADE")
    class_name: str = Field(sa_type=String(100), min_length=1, max_length=100)
    academic_year: int  # Ano
    academic_term: int  # Periodo


class ReportCard(SQLModel, table=True):
    """A student report card extracted from a batch PDF."""

    __tablename__ = "report_cards"
    __table_args__ = (
        UniqueConstraint(
            "batch_id", "display_name", name="uq_report_card_batch_display_name"
        ),
        UniqueConstraint("storage_key", name="uq_report_card_storage_key"),
    )

    id: int | None = Field(default=None, primary_key=True)
    batch_id: int = Field(foreign_key="report_card_batches.id", ondelete="CASCADE")
    student_name: str = Field(sa_type=String(255), min_length=1, max_length=255)
    display_name: str = Field(sa_type=String(255), min_length=1, max_length=255)
    storage_key: str = Field(sa_type=String(512), min_length=1, max_length=512)


class CurrentAcademicPeriod(SQLModel, table=True):
    """The configured default academic year and term for report-card queries."""

    __tablename__ = "current_academic_period"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_current_academic_period_singleton"),
        CheckConstraint("academic_year > 0", name="ck_current_academic_period_year"),
        CheckConstraint(
            "academic_term IN (1, 2, 3)", name="ck_current_academic_period_term"
        ),
    )

    id: int = Field(default=1, primary_key=True)
    academic_year: int  # Ano
    academic_term: int  # Periodo
