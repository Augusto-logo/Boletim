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
    class_name: str


@dataclass(frozen=True)
class ProcessedBatch:
    """A fully parsed batch ready for persistence."""

    academic_period: AcademicPeriod
    reports: tuple[IndividualReport, ...]


@dataclass(frozen=True)
class ProcessedUpload:
    """All class batches processed from one source PDF."""

    batches: tuple[ProcessedBatch, ...]


@dataclass(frozen=True)
class ReportCardPdf:
    """Private PDF bytes and the display metadata needed by the sender."""

    content: bytes
    filename: str
    display_name: str


@dataclass(frozen=True)
class ReportCardListItemData:
    """Report-card listing data assembled from batch and individual records."""

    course: str
    class_name: str
    academic_year: int
    academic_term: int
    report_card_id: int
    student_name: str


@dataclass(frozen=True)
class ReportCardSelectionStudentData:
    report_card_id: int
    student_name: str


@dataclass(frozen=True)
class ReportCardSelectionClassData:
    class_name: str
    students: tuple[ReportCardSelectionStudentData, ...]


@dataclass(frozen=True)
class ReportCardSelectionCourseData:
    course_id: int
    course_name: str
    classes: tuple[ReportCardSelectionClassData, ...]


@dataclass(frozen=True)
class ReportCardSelectionOptionsData:
    academic_year: int
    academic_term: int
    courses: tuple[ReportCardSelectionCourseData, ...]


@dataclass(frozen=True)
class ReportCardBatchListItemData:
    """Batch summary used by the Superusuário's report-card table."""

    batch_id: int
    course: str
    class_name: str
    academic_year: int
    academic_term: int
    report_count: int
    password: str


@dataclass(frozen=True)
class ReportCardBatchDeletionData:
    """Result of deleting a batch and the reports that belong to it."""

    batch_id: int
    course: str
    class_name: str
    academic_year: int
    academic_term: int
    deleted: bool
    initial_report_card_count: int
    deleted_report_card_count: int
    deleted_file_count: int
    missing_file_count: int
    remaining_report_card_count: int
    errors: list[str]


class BatchCreatedResponse(BaseModel):
    """Summary returned after a report-card batch is imported."""

    batches: list["BatchCreatedItem"]


class BatchCreatedItem(BaseModel):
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


class ReportCardSelectionStudent(BaseModel):
    report_card_id: int
    student_name: str


class ReportCardSelectionClass(BaseModel):
    class_name: str
    students: list[ReportCardSelectionStudent]


class ReportCardSelectionCourse(BaseModel):
    course_id: int
    course_name: str
    classes: list[ReportCardSelectionClass]


class ReportCardSelectionOptions(BaseModel):
    academic_year: int
    academic_term: int
    courses: list[ReportCardSelectionCourse]


class ReportCardBatchListItem(BaseModel):
    """Summary of an imported batch, including its individual report count."""

    batch_id: int
    course: str
    class_name: str
    academic_year: int
    academic_term: int
    report_count: int
    password: str


class ReportCardBatchDeletionResponse(BaseModel):
    """Batch deletion outcome, including any reports left after partial failure."""

    batch_id: int
    course: str
    class_name: str
    academic_year: int
    academic_term: int
    deleted: bool
    initial_report_card_count: int
    deleted_report_card_count: int
    deleted_file_count: int
    missing_file_count: int
    remaining_report_card_count: int
    errors: list[str]
    error_count: int


class AcademicPeriodPayload(BaseModel):
    """Request and response schema for the configured current period."""

    model_config = ConfigDict(extra="forbid")

    academic_year: int = Field(gt=0)
    academic_term: int = Field(ge=1, le=3)
