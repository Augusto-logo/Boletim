"""Business operations for processing report-card batch PDFs."""

import asyncio
import re
import unicodedata
from io import BytesIO
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import AccountRole, User, UserCourseAssignment
from courses.models import Course
from courses.schemas import normalize_course_name
from courses.services import CourseNotFound
from report_cards.models import CurrentAcademicPeriod, ReportCard, ReportCardBatch
from report_cards.schemas import (
    AcademicPeriod,
    IndividualReport,
    ProcessedBatch,
    ReportCardBatchDeletionData,
    ReportCardBatchListItemData,
    ReportCardListItemData,
    ReportCardSelectionClassData,
    ReportCardSelectionCourseData,
    ReportCardSelectionOptionsData,
    ReportCardSelectionStudentData,
)
from report_cards.utils import (
    ACADEMIC_DATA_PATTERN,
    MAX_UPLOAD_BYTES,
    STUDENT_NAME_PATTERN,
    get_storage_dir,
)


class PdfProcessingError(Exception):
    """Raised when a batch PDF is invalid or expected data cannot be read."""


class AcademicDataMismatch(PdfProcessingError):
    """Raised when academic fields differ between first and last students."""


class DuplicateReportCardBatch(Exception):
    """Raised when the academic period already has a report-card batch."""


class CurrentPeriodNotConfigured(Exception):
    """Raised when a query relies on an unset current academic period."""


class ReportCardNotFound(Exception):
    """Raised when a report-card record or its private PDF is unavailable."""


class ReportCardBatchNotFound(Exception):
    """Raised when a requested report-card batch does not exist."""


class ReportCardAccessDenied(Exception):
    """Raised when a Professor tries to access a course outside their assignments."""


def process_batch_pdf(pdf_bytes: bytes) -> ProcessedBatch:
    """Validate a batch, extract metadata, and split it into individual PDFs."""
    if not pdf_bytes:
        raise PdfProcessingError("The uploaded PDF is empty")
    if len(pdf_bytes) > MAX_UPLOAD_BYTES:
        raise PdfProcessingError("PDF exceeds the 20 MB upload limit")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise PdfProcessingError("Uploaded file is not a PDF")

    try:
        reader = PdfReader(BytesIO(pdf_bytes), strict=True)
        if reader.is_encrypted:
            raise PdfProcessingError("Encrypted PDFs are not supported")
        page_count = len(reader.pages)
        if page_count == 0 or page_count % 2 != 0:
            raise PdfProcessingError("PDF must contain a non-zero even number of pages")

        texts = [page.extract_text() or "" for page in reader.pages]
    except PdfProcessingError:
        raise
    except (PdfReadError, ValueError, OSError) as error:
        raise PdfProcessingError("Unable to read uploaded PDF") from error

    first_period = _extract_academic_period("\n".join(texts[:2]))
    last_period = _extract_academic_period("\n".join(texts[-2:]))
    if first_period != last_period:
        raise AcademicDataMismatch(
            "Course, class, or academic period differs between the "
            "first and last student"
        )

    reports: list[IndividualReport] = []
    for page_index in range(0, page_count, 2):
        student_text = "\n".join(texts[page_index : page_index + 2])
        name_match = STUDENT_NAME_PATTERN.search(student_text)
        if name_match is None:
            raise PdfProcessingError(
                "Unable to extract student name for pages "
                f"{page_index + 1}-{page_index + 2}"
            )
        student_name = " ".join(name_match.group("name").split())
        if not student_name:
            raise PdfProcessingError(
                f"Student name is blank for pages {page_index + 1}-{page_index + 2}"
            )

        writer = PdfWriter()
        writer.add_page(reader.pages[page_index])
        writer.add_page(reader.pages[page_index + 1])
        output = BytesIO()
        writer.write(output)
        reports.append(IndividualReport(student_name, output.getvalue()))

    return ProcessedBatch(first_period, tuple(reports))


def _extract_academic_period(text: str) -> AcademicPeriod:
    match = ACADEMIC_DATA_PATTERN.search(text)
    if match is None:
        raise PdfProcessingError(
            "Unable to extract course, class, and academic period from PDF"
        )
    course = " ".join(match.group("course").split())
    class_name = match.group("class_name").strip()
    if not course or not class_name:
        raise PdfProcessingError("Course and class values cannot be blank")
    return AcademicPeriod(
        course=course,
        class_name=class_name,
        year=int(match.group("year")),
        term=int(match.group("term")),
    )


async def persist_processed_batch(
    session: AsyncSession,
    processed: ProcessedBatch,
    course: Course,
    storage_dir: Path | None = None,
) -> ReportCardBatch:
    """Persist all individual PDFs and their records, compensating on failure."""
    root = storage_dir or get_storage_dir()
    academic = processed.academic_period
    batch = ReportCardBatch(
        course_id=cast(int, course.id),
        class_name=academic.class_name,
        academic_year=academic.year,
        academic_term=academic.term,
    )
    token = uuid4().hex
    staging_dir = root / ".staging" / token
    staged_paths: list[tuple[Path, Path]] = []
    final_paths: list[Path] = []

    try:
        session.add(batch)
        await session.flush()
        if batch.id is None:
            raise RuntimeError("Report-card batch was not assigned an ID")

        display_names = _make_display_names(
            [report.student_name for report in processed.reports]
        )
        reports = [
            ReportCard(
                batch_id=batch.id,
                student_name=report.student_name,
                display_name=display_name,
                storage_key=f".staging/{token}/{index}.pdf",
            )
            for index, (report, display_name) in enumerate(
                zip(processed.reports, display_names, strict=True)
            )
        ]
        session.add_all(reports)
        await session.flush()
        for report_record in reports:
            if report_record.id is None:
                raise RuntimeError("Report-card record was not assigned an ID")
            storage_key = _make_storage_key(report_record.id)
            report_record.storage_key = storage_key
            final_path = root / storage_key
            staged_path = staging_dir / f"{report_record.id}.pdf"
            staged_paths.append((staged_path, final_path))
            final_paths.append(final_path)

        await asyncio.to_thread(
            _write_staged_files, staging_dir, staged_paths, processed
        )
        await session.flush()

        await asyncio.to_thread(_move_to_final_storage, staged_paths)
        await session.commit()
        try:
            await asyncio.to_thread(_remove_paths, [], staging_dir)
        except OSError:
            # A stale private staging directory is recoverable; committed reports
            # must not be removed after the database transaction has succeeded.
            pass
        return batch
    except IntegrityError as error:
        await session.rollback()
        await asyncio.to_thread(_remove_paths, final_paths, staging_dir)
        if _is_duplicate_batch_error(error):
            raise DuplicateReportCardBatch from error
        raise
    except Exception:
        await session.rollback()
        await asyncio.to_thread(_remove_paths, final_paths, staging_dir)
        raise


async def resolve_course_for_pdf(session: AsyncSession, extracted_name: str) -> Course:
    """Find a canonical course by its case- and whitespace-normalized name."""
    course_model = cast(Any, Course)
    normalized_name = normalize_course_name(extracted_name)
    course = await session.scalar(
        select(Course).where(course_model.normalized_name == normalized_name)
    )
    if course is None:
        raise CourseNotFound
    return course


async def ensure_course_access(
    session: AsyncSession, user: User, course_id: int
) -> None:
    """Allow Administrators all courses and Professors assigned courses only."""
    if user.role == AccountRole.ADMINISTRATOR.value:
        return
    assignment_model = cast(Any, UserCourseAssignment)
    assigned = await session.scalar(
        select(assignment_model.user_id).where(
            assignment_model.user_id == user.id,
            assignment_model.course_id == course_id,
        )
    )
    if assigned is None:
        raise ReportCardAccessDenied


async def ensure_report_card_access(
    session: AsyncSession, user: User, report_card_id: int
) -> None:
    """Authorize a PDF operation using the course linked to its batch."""
    report_model = cast(Any, ReportCard)
    batch_model = cast(Any, ReportCardBatch)
    course_id = await session.scalar(
        select(batch_model.course_id)
        .join(report_model, report_model.batch_id == batch_model.id)
        .where(report_model.id == report_card_id)
    )
    if course_id is None:
        raise ReportCardNotFound
    await ensure_course_access(session, user, course_id)


def _make_display_names(student_names: list[str]) -> list[str]:
    keys = [" ".join(name.split()).casefold() for name in student_names]
    totals: dict[str, int] = {}
    for key in keys:
        totals[key] = totals.get(key, 0) + 1

    occurrences: dict[str, int] = {}
    duplicate_names: list[str | None] = []
    reserved: set[str] = set()
    for name, key in zip(student_names, keys, strict=True):
        if totals[key] == 1:
            duplicate_names.append(None)
            continue
        occurrences[key] = occurrences.get(key, 0) + 1
        display_name = f"{name} ({occurrences[key]})"
        duplicate_names.append(display_name)
        reserved.add(display_name.casefold())

    used: set[str] = set()
    display_names: list[str] = []
    for name, duplicate_name in zip(student_names, duplicate_names, strict=True):
        if duplicate_name is not None:
            display_name = duplicate_name
        else:
            display_name = name
            suffix = 1
            while (
                display_name.casefold() in reserved or display_name.casefold() in used
            ):
                display_name = f"{name} ({suffix})"
                suffix += 1
        display_names.append(display_name)
        used.add(display_name.casefold())
    return display_names


def _make_whatsapp_attachment_filename(display_name: str) -> str:
    """Sanitize a display name for the outgoing attachment, not its storage key."""
    safe_name = "".join(
        "_"
        if character in "/\\" or unicodedata.category(character) == "Cc"
        else character
        for character in display_name
    ).rstrip(" .")
    if not safe_name:
        safe_name = "aluno"
    return f"{safe_name}.pdf"


def _make_storage_key(report_id: int) -> str:
    return f"{report_id}.pdf"


def _write_staged_files(
    staging_dir: Path,
    staged_paths: list[tuple[Path, Path]],
    processed: ProcessedBatch,
) -> None:
    staging_dir.mkdir(parents=True, exist_ok=False)
    for (staged_path, _), report in zip(staged_paths, processed.reports, strict=True):
        staged_path.write_bytes(report.pdf_bytes)


def _move_to_final_storage(staged_paths: list[tuple[Path, Path]]) -> None:
    for staged_path, final_path in staged_paths:
        final_path.parent.mkdir(parents=True, exist_ok=True)
        staged_path.replace(final_path)


def _remove_paths(paths: list[Path], staging_dir: Path) -> None:
    for path in paths:
        path.unlink(missing_ok=True)
    if staging_dir.exists():
        for path in staging_dir.iterdir():
            path.unlink(missing_ok=True)
        staging_dir.rmdir()


def _is_duplicate_batch_error(error: IntegrityError) -> bool:
    """Recognize only the academic-period unique constraint as a duplicate."""
    message = str(error.orig)
    return "uq_report_card_batch_academic_period" in message or bool(
        re.search(
            r"UNIQUE constraint failed: report_card_batches\.course_id, "
            r"report_card_batches\.class_name, report_card_batches\.academic_year, "
            r"report_card_batches\.academic_term",
            message,
        )
    )


async def get_current_academic_period(
    session: AsyncSession,
) -> CurrentAcademicPeriod:
    """Return the configured period or raise when initial setup is incomplete."""
    period = await session.get(CurrentAcademicPeriod, 1)
    if period is None:
        raise CurrentPeriodNotConfigured
    return period


async def set_current_academic_period(
    session: AsyncSession, academic_year: int, academic_term: int
) -> CurrentAcademicPeriod:
    """Create or update the single current academic-period setting."""
    period = await session.get(CurrentAcademicPeriod, 1)
    if period is None:
        period = CurrentAcademicPeriod(
            id=1, academic_year=academic_year, academic_term=academic_term
        )
        session.add(period)
    else:
        period.academic_year = academic_year
        period.academic_term = academic_term
    await session.commit()
    await session.refresh(period)
    return period


async def list_report_cards(
    session: AsyncSession,
    course_id: int,
    class_name: str,
    academic_year: int | None,
    academic_term: int | None,
) -> list[ReportCardListItemData]:
    """Find individual report-card names for one academic selection."""
    if academic_year is None and academic_term is None:
        current = await get_current_academic_period(session)
        academic_year = current.academic_year
        academic_term = current.academic_term
    if academic_year is None or academic_term is None:
        raise ValueError("Academic year and term must be provided together")

    batch_model = cast(Any, ReportCardBatch)
    report_model = cast(Any, ReportCard)
    course_model = cast(Any, Course)
    result = await session.execute(
        select(ReportCardBatch, ReportCard, Course)
        .join(report_model, report_model.batch_id == batch_model.id)
        .join(course_model, course_model.id == batch_model.course_id)
        .where(
            batch_model.course_id == course_id,
            batch_model.class_name == class_name,
            batch_model.academic_year == academic_year,
            batch_model.academic_term == academic_term,
        )
        .order_by(report_model.display_name, report_model.id)
    )
    return [
        ReportCardListItemData(
            course=course.name,
            class_name=batch.class_name,
            academic_year=batch.academic_year,
            academic_term=batch.academic_term,
            report_card_id=cast(int, report.id),
            student_name=report.display_name,
        )
        for batch, report, course in result
    ]


async def list_report_card_selection_options(
    session: AsyncSession, user: User
) -> ReportCardSelectionOptionsData:
    """List current-period choices the user is allowed to send."""
    period = await get_current_academic_period(session)
    batch_model = cast(Any, ReportCardBatch)
    report_model = cast(Any, ReportCard)
    course_model = cast(Any, Course)
    statement = (
        select(ReportCardBatch, ReportCard, Course)
        .join(report_model, report_model.batch_id == batch_model.id)
        .join(course_model, course_model.id == batch_model.course_id)
        .where(
            batch_model.academic_year == period.academic_year,
            batch_model.academic_term == period.academic_term,
        )
    )
    if user.role != AccountRole.ADMINISTRATOR.value:
        assignment_model = cast(Any, UserCourseAssignment)
        statement = statement.join(
            assignment_model, assignment_model.course_id == batch_model.course_id
        ).where(assignment_model.user_id == user.id)
    result = await session.execute(
        statement.order_by(
            course_model.name,
            batch_model.class_name,
            report_model.display_name,
            report_model.id,
        )
    )

    course_names: dict[int, str] = {}
    class_students: dict[int, dict[str, list[ReportCardSelectionStudentData]]] = {}
    for batch_row, report_row, course_row in result:
        batch = batch_row
        report = report_row
        course = course_row
        course_id = cast(int, course.id)
        course_names[course_id] = course.name
        students_by_class = class_students.setdefault(course_id, {})
        students_by_class.setdefault(batch.class_name, []).append(
            ReportCardSelectionStudentData(
                report_card_id=cast(int, report.id),
                student_name=report.display_name,
            )
        )

    courses = tuple(
        ReportCardSelectionCourseData(
            course_id=course_id,
            course_name=course_names[course_id],
            classes=tuple(
                ReportCardSelectionClassData(
                    class_name=class_name,
                    students=tuple(students),
                )
                for class_name, students in sorted(class_students[course_id].items())
            ),
        )
        for course_id in sorted(class_students, key=lambda item: course_names[item])
    )
    return ReportCardSelectionOptionsData(
        academic_year=period.academic_year,
        academic_term=period.academic_term,
        courses=courses,
    )


async def list_report_card_batches(
    session: AsyncSession,
) -> list[ReportCardBatchListItemData]:
    """List all imported batches with the number of individual report cards."""
    batch_model = cast(Any, ReportCardBatch)
    report_model = cast(Any, ReportCard)
    course_model = cast(Any, Course)
    result = await session.execute(
        select(
            batch_model,
            course_model.name,
            func.count(report_model.id),
        )
        .join(course_model, course_model.id == batch_model.course_id)
        .outerjoin(report_model, report_model.batch_id == batch_model.id)
        .group_by(batch_model.id, course_model.name)
        .order_by(
            batch_model.academic_year.desc(),
            batch_model.academic_term.desc(),
            course_model.name,
            batch_model.class_name,
        )
    )
    batches: list[ReportCardBatchListItemData] = []
    for batch_row, course_name, report_count in result:
        batch = cast(ReportCardBatch, batch_row)
        batches.append(
            ReportCardBatchListItemData(
                batch_id=cast(int, batch.id),
                course=cast(str, course_name),
                class_name=batch.class_name,
                academic_year=batch.academic_year,
                academic_term=batch.academic_term,
                report_count=cast(int, report_count),
            )
        )
    return batches


async def delete_report_card_batch(
    session: AsyncSession, batch_id: int
) -> ReportCardBatchDeletionData:
    """Delete one batch and its reports, reporting any files/records left behind."""
    report_model = cast(Any, ReportCard)
    course_model = cast(Any, Course)
    batch = await session.get(ReportCardBatch, batch_id)
    if batch is None:
        raise ReportCardBatchNotFound
    class_name = batch.class_name
    academic_year = batch.academic_year
    academic_term = batch.academic_term

    course_name = cast(
        str,
        await session.scalar(
            select(course_model.name).where(course_model.id == batch.course_id)
        ),
    )
    initial_reports = cast(
        list[tuple[int, str]],
        list(
            await session.execute(
                select(report_model.id, report_model.storage_key).where(
                    report_model.batch_id == batch_id
                )
            )
        ),
    )
    removable_report_ids: list[int] = []
    deleted_file_count = 0
    missing_file_count = 0
    errors: list[str] = []
    storage_root = get_storage_dir().resolve()

    for report_id, storage_key in initial_reports:
        try:
            path = (storage_root / storage_key).resolve()
            if not path.is_relative_to(storage_root):
                raise OSError("Stored file path is outside the report-card volume")
            await asyncio.to_thread(_remove_report_card_file, path)
            deleted_file_count += 1
            removable_report_ids.append(report_id)
        except FileNotFoundError:
            missing_file_count += 1
            removable_report_ids.append(report_id)
        except OSError as error:
            errors.append(f"Report card {report_id}: unable to remove PDF ({error})")

    try:
        if removable_report_ids:
            await session.execute(
                delete(report_model).where(report_model.id.in_(removable_report_ids))
            )
            await session.commit()
    except Exception as error:
        await session.rollback()
        errors.append(f"Unable to remove report-card records: {error}")

    remaining_report_count = int(
        await session.scalar(
            select(func.count())
            .select_from(report_model)
            .where(report_model.batch_id == batch_id)
        )
        or 0
    )
    if remaining_report_count == 0:
        try:
            batch_to_delete = await session.get(ReportCardBatch, batch_id)
            if batch_to_delete is not None:
                await session.delete(batch_to_delete)
                await session.commit()
        except Exception as error:
            await session.rollback()
            errors.append(f"Unable to remove batch: {error}")

    deleted = await session.get(ReportCardBatch, batch_id) is None
    return ReportCardBatchDeletionData(
        batch_id=batch_id,
        course=course_name,
        class_name=class_name,
        academic_year=academic_year,
        academic_term=academic_term,
        deleted=deleted,
        initial_report_card_count=len(initial_reports),
        deleted_report_card_count=len(initial_reports) - remaining_report_count,
        deleted_file_count=deleted_file_count,
        missing_file_count=missing_file_count,
        remaining_report_card_count=remaining_report_count,
        errors=errors,
    )


async def get_report_card_pdf(
    session: AsyncSession, report_card_id: int
) -> tuple[bytes, str]:
    """Resolve an individual report PDF by its database ID, never by client path."""
    report = await session.get(ReportCard, report_card_id)
    if report is None:
        raise ReportCardNotFound

    storage_dir = get_storage_dir().resolve()
    pdf_path = (storage_dir / report.storage_key).resolve()
    if not pdf_path.is_relative_to(storage_dir):
        raise ReportCardNotFound
    try:
        pdf_bytes = await asyncio.to_thread(pdf_path.read_bytes)
    except OSError as error:
        raise ReportCardNotFound from error
    return pdf_bytes, _make_whatsapp_attachment_filename(report.display_name)


def _remove_report_card_file(path: Path) -> None:
    """Remove one PDF from private storage."""
    path.unlink()
