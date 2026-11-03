"""Data structures used by report-card processing services."""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class AcademicPeriod:
    """Academic course, class, year, and term extracted from a document."""

    course: str
    class_name: str
    year: int
    term: int


@dataclass(frozen=True)
class IndividualReport:
    """An extracted student's original name and two-page PDF bytes."""

    student_name: str
    pdf_bytes: bytes


@dataclass(frozen=True)
class ProcessedBatch:
    """A fully parsed batch ready for persistence."""

    academic_period: AcademicPeriod
    reports: tuple[IndividualReport, ...]


@dataclass(frozen=True)
class ReportCardListItemData:
    """Report-card listing data assembled from batch and individual records."""

    course: str
    class_name: str
    academic_year: int
    academic_term: int
    report_card_id: int
    student_name: str


class BatchCreatedResponse(BaseModel):
    """Summary returned after a report-card batch is imported."""

    batch_id: int
    course: str
    class_name: str
    academic_year: int
    academic_term: int
    report_count: int


class ReportCardListItem(BaseModel):
    """Public report-card data used to populate the selection form."""

    course: str
    class_name: str
    academic_year: int
    academic_term: int
    report_card_id: int
    student_name: str


class AcademicPeriodPayload(BaseModel):
    """Request and response schema for the configured current period."""

    model_config = ConfigDict(extra="forbid")

    academic_year: int = Field(gt=0)
    academic_term: int = Field(ge=1, le=3)
