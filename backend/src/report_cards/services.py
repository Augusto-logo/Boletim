"""Business operations for processing report-card batch PDFs."""

import asyncio
import re
import shutil
import unicodedata
from io import BytesIO
from pathlib import Path
from secrets import token_urlsafe
from typing import Any, cast
from uuid import uuid4

import pdfplumber
from pdfplumber.pdf import PDF
from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions
from pypdf.errors import PdfReadError
from pypdf.generic import DecodedStreamObject, NameObject
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from audit.config import AuditAction, AuditResult, AuditTargetType
from audit.schemas import AuditActor
from audit.services import record_event, record_event_safely
from courses.models import Course
from report_cards.models import CurrentAcademicPeriod, ReportCard, ReportCardBatch
from report_cards.schemas import (
    AcademicPeriod,
    IndividualReport,
    ProcessedBatch,
    ReportCardBatchDeletionData,
    ReportCardBatchListItemData,
    ReportCardListItemData,
    ReportCardPdf,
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
    """Raised when course or academic period differs between students."""


class DuplicateReportCardBatch(Exception):
    """Raised when the academic period already has a report-card batch."""


class DuplicateReportCardBatches(Exception):
    """Raised when any class batch already exists for a multi-class upload."""


class CurrentPeriodNotConfigured(Exception):
    """Raised when a query relies on an unset current academic period."""


class ReportCardNotFound(Exception):
    """Raised when a report-card record or its private PDF is unavailable."""


class ReportCardBatchNotFound(Exception):
    """Raised when a requested report-card batch does not exist."""


GRADE_FINAL_HEADERS = frozenset({"NF1", "NF2", "N3"})
GRADE_COLOR_HEADERS = GRADE_FINAL_HEADERS | {"MFD/CONCEITO"}
GRADE_HEADER_LOOKUP = {
    "nf1": "NF1",
    "nf2": "NF2",
    "n3": "N3",
}
PERIOD_NOTE_THRESHOLDS = {
    1: ("NF1", 18),
    2: ("NF2", 21),
    3: ("N3", 21),
}
PERIOD_MFD_THRESHOLDS = {1: 18, 2: 39, 3: 60}
GRADE_FILL_COLOR = (1.0, 0.8, 0.8)
GRADE_COLUMN_X_TOLERANCE = 16
GRADE_FILL_HORIZONTAL_INSET = 0.05
GRADE_CELL_HORIZONTAL_INSET = 1.5


def derive_pdf_password(year: int, term: int) -> str:
    """Derive the immutable opening password from an academic period."""
    return f"sje{year}{term}"


def process_batch_pdf(pdf_bytes: bytes) -> tuple[ProcessedBatch, ...]:
    """Validate, transform, encrypt, and split an institutional batch."""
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

        analyzed_pages = _analyze_batch_with_pdfplumber(pdf_bytes, page_count)
        texts = [text for text, _ in analyzed_pages]
    except PdfProcessingError:
        raise
    except (PdfReadError, ValueError, OSError) as error:
        raise PdfProcessingError("Unable to read uploaded PDF") from error

    grouped: dict[str, tuple[AcademicPeriod, list[IndividualReport]]] = {}
    reference_period: AcademicPeriod | None = None
    for page_index in range(0, page_count, 2):
        student_text = "\n".join(texts[page_index : page_index + 2])
        academic = _extract_academic_period(student_text)
        if reference_period is None:
            reference_period = academic
        elif (academic.course, academic.year, academic.term) != (
            reference_period.course,
            reference_period.year,
            reference_period.term,
        ):
            raise AcademicDataMismatch(
                "Course or academic period differs between students"
            )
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
        for source_page_index in range(page_index, page_index + 2):
            page = reader.pages[source_page_index]
            writer.add_page(page)
            page = writer.pages[-1]
            for rectangle in analyzed_pages[source_page_index][1]:
                _apply_cell_fill(page, rectangle)

        password = derive_pdf_password(academic.year, academic.term)
        output = BytesIO()
        writer.encrypt(
            user_password=password,
            owner_password=token_urlsafe(32),
            permissions_flag=(
                UserAccessPermissions.PRINT
                | UserAccessPermissions.MODIFY
                | UserAccessPermissions.ADD_OR_MODIFY
                | UserAccessPermissions.EXTRACT
                | UserAccessPermissions.FILL_FORM_FIELDS
                | UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS
                | UserAccessPermissions.ASSEMBLE_DOC
                | UserAccessPermissions.PRINT_TO_REPRESENTATION
            ),
            algorithm="AES-128",
        )
        writer.write(output)
        if academic.class_name not in grouped:
            grouped[academic.class_name] = (academic, [])
        grouped[academic.class_name][1].append(
            IndividualReport(student_name, output.getvalue(), academic.class_name)
        )

    return tuple(
        ProcessedBatch(academic_period, tuple(reports))
        for academic_period, reports in grouped.values()
    )


def _find_low_grade_rectangles(
    document: PDF,
    academic_terms: list[int],
) -> list[list[tuple[float, float, float, float]]]:
    """Locate low-grade cells in a report table using PDF word geometry."""
    rectangles: list[list[tuple[float, float, float, float]]] = []
    try:
        if not document.pages or len(document.pages) % 2:
            raise PdfProcessingError("PDF must contain a non-zero even number of pages")
        if len(academic_terms) * 2 != len(document.pages):
            raise PdfProcessingError("Unable to associate grades with academic periods")
        if any(term not in PERIOD_NOTE_THRESHOLDS for term in academic_terms):
            raise PdfProcessingError("Unsupported academic period for grade coloring")
        for page_number, page in enumerate(document.pages):
            academic_term = academic_terms[page_number // 2]
            extracted_words = page.extract_words()
            if page_number % 2 == 1:
                repeated_headers = _find_grade_headers(extracted_words)
                repeated_set = {header for header, _, _ in repeated_headers}
                if GRADE_FINAL_HEADERS.issubset(repeated_set):
                    header_positions = _select_header_row(repeated_headers)
                    target_note_header, _ = PERIOD_NOTE_THRESHOLDS[academic_term]
                    selected_headers = [
                        item
                        for item in header_positions
                        if item[0] in {target_note_header, "MFD/CONCEITO"}
                    ]
                    continued_page_rectangles: list[
                        tuple[float, float, float, float]
                    ] = []
                    table_bottom = _grade_table_bottom(
                        extracted_words, selected_headers
                    )
                    for header, x, header_top in selected_headers:
                        for word in _grade_column_words(
                            extracted_words, x, header_top, table_bottom
                        ):
                            value = word["text"].strip()
                            if not _should_color_grade(value, header, academic_term):
                                continue
                            continued_page_rectangles.append(
                                _grade_cell_rectangle(page, word)
                            )
                    rectangles.append(continued_page_rectangles)
                    continue

                if not any(
                    word["text"].strip().casefold().startswith("legenda")
                    or word["text"].strip().casefold().startswith("n1e,")
                    for word in extracted_words
                ):
                    raise PdfProcessingError(
                        "Unable to recognize grade table header on page "
                        f"{page_number + 1}"
                    )
                # Institutional batches pair each student's grade sheet with
                # a legend page; only analyze page one of each pair.
                rectangles.append([])
                continue

            found_headers = _find_grade_headers(extracted_words)
            header_positions = _select_header_row(found_headers)
            recognized_headers = {header for header, _, _ in header_positions}
            if not GRADE_FINAL_HEADERS.issubset(recognized_headers):
                raise PdfProcessingError(
                    f"Unable to recognize grade table header on page {page_number + 1}"
                )
            target_note_header, _ = PERIOD_NOTE_THRESHOLDS[academic_term]
            selected_headers = [
                item
                for item in header_positions
                if item[0] in {target_note_header, "MFD/CONCEITO"}
            ]

            page_rectangles: list[tuple[float, float, float, float]] = []
            words = extracted_words
            table_bottom = _grade_table_bottom(words, selected_headers)
            for header, x, header_top in selected_headers:
                column_words = _grade_column_words(words, x, header_top, table_bottom)
                for word in column_words:
                    value = word["text"].strip()
                    if not _should_color_grade(value, header, academic_term):
                        continue
                    page_rectangles.append(_grade_cell_rectangle(page, word))
            rectangles.append(page_rectangles)
    except PdfProcessingError:
        raise
    except Exception as error:
        raise PdfProcessingError("Unable to analyze report-card grade table") from error
    return rectangles


def _find_grade_headers(
    words: list[dict[str, Any]],
) -> list[tuple[str, float, float]]:
    headers: list[tuple[str, float, float]] = []
    for word in words:
        normalized = word["text"].strip().casefold()
        header = GRADE_HEADER_LOOKUP.get(normalized)
        if header is not None:
            headers.append((header, word["x0"], word["top"]))
    mfd_headers = [
        mfd_header
        for index, word in enumerate(words)
        if (mfd_header := _find_mfd_conceito_header(words, index, word)) is not None
    ]
    if mfd_headers:
        headers.append(min(mfd_headers, key=lambda item: item[2]))
    return headers


def _find_mfd_conceito_header(
    words: list[dict[str, Any]], index: int, word: dict[str, Any]
) -> tuple[str, float, float] | None:
    normalized = word["text"].strip().casefold()
    if normalized in {"mfd/conceito", "mfdconceito"}:
        return ("MFD/CONCEITO", (word["x0"] + word["x1"]) / 2, word["top"])
    if normalized not in {"mfd/", "mfd"}:
        return None

    center_x = (word["x0"] + word["x1"]) / 2
    concept = next(
        (
            candidate
            for candidate in words[index + 1 :]
            if candidate["text"].strip().casefold() == "conceito"
            and abs(candidate["top"] - word["top"]) <= 14
            and abs((candidate["x0"] + candidate["x1"]) / 2 - center_x)
            <= GRADE_COLUMN_X_TOLERANCE
        ),
        None,
    )
    if concept is None:
        return None
    concept_center = (concept["x0"] + concept["x1"]) / 2
    return (
        "MFD/CONCEITO",
        (center_x + concept_center) / 2,
        min(word["top"], concept["top"]),
    )


def _grade_column_words(
    words: list[dict[str, Any]], x: float, header_top: float, table_bottom: float
) -> list[dict[str, Any]]:
    row_words: dict[int, list[dict[str, Any]]] = {}
    for word in words:
        if word["top"] <= header_top + 3 or word["bottom"] >= table_bottom:
            continue
        row_key = round(word["top"])
        row_words.setdefault(row_key, []).append(word)

    values: list[dict[str, Any]] = []
    for row in row_words.values():
        row_text = [
            word
            for word in row
            if word["text"].strip().casefold() not in {"total", "legenda"}
        ]
        candidates = [
            word
            for word in row_text
            if abs((word["x0"] + word["x1"]) / 2 - x) < GRADE_COLUMN_X_TOLERANCE
        ]
        if candidates:
            values.append(
                min(
                    candidates,
                    key=lambda word: abs((word["x0"] + word["x1"]) / 2 - x),
                )
            )
            continue
    return values


def _grade_table_bottom(
    words: list[dict[str, Any]], headers: list[tuple[str, float, float]]
) -> float:
    header_top = min(top for _, _, top in headers)
    total_words = [
        word["top"]
        for word in words
        if word["text"].strip().casefold() == "total" and word["top"] > header_top
    ]
    return min(total_words) if total_words else float("inf")


def _grade_cell_rectangle(
    page: Any, word: dict[str, Any]
) -> tuple[float, float, float, float]:
    cell_left, cell_right = _grade_cell_horizontal_bounds(page, word)
    return (
        cell_left,
        max(0.0, word["top"] - 3),
        cell_right,
        min(float(page.height), word["bottom"] + 3),
    )


def _grade_cell_horizontal_bounds(
    page: Any, word: dict[str, Any]
) -> tuple[float, float]:
    """Return the detected vertical cell borders, inset to avoid painting them."""
    page_lines = getattr(page, "lines", [])
    left_candidates = [
        line["x0"]
        for line in page_lines
        if abs(line["x0"] - line["x1"]) <= 1
        and line["x0"] <= word["x0"]
        and word["x0"] - line["x0"] <= GRADE_COLUMN_X_TOLERANCE * 2
        and line["top"] <= word["top"]
        and line["bottom"] >= word["bottom"]
    ]
    right_candidates = [
        line["x0"]
        for line in page_lines
        if abs(line["x0"] - line["x1"]) <= 1
        and line["x0"] >= word["x1"]
        and line["x0"] - word["x1"] <= GRADE_COLUMN_X_TOLERANCE * 2
        and line["top"] <= word["top"]
        and line["bottom"] >= word["bottom"]
    ]
    if left_candidates and right_candidates:
        return (
            max(left_candidates) + GRADE_CELL_HORIZONTAL_INSET,
            min(right_candidates) - GRADE_CELL_HORIZONTAL_INSET,
        )

    # For borderless tables, fall back to a reduced estimate around the value.
    estimated_left = max(0.0, word["x0"] - GRADE_COLUMN_X_TOLERANCE)
    estimated_right = min(float(page.width), word["x1"] + GRADE_COLUMN_X_TOLERANCE)
    inset = (estimated_right - estimated_left) * GRADE_FILL_HORIZONTAL_INSET
    return estimated_left + inset, estimated_right - inset


def _select_header_row(
    headers: list[tuple[str, float, float]],
) -> list[tuple[str, float, float]]:
    rows: dict[float, list[tuple[str, float, float]]] = {}
    for header in headers:
        row_top = round(header[2])
        rows.setdefault(row_top, []).append(header)
    if not rows:
        return []
    selected = max(
        rows.values(),
        key=lambda row: len({item[0] for item in row if item[0] != "MFD/CONCEITO"}),
    )
    mfd_header = next(
        (header for header in headers if header[0] == "MFD/CONCEITO"), None
    )
    if mfd_header is not None and mfd_header not in selected:
        selected = [*selected, mfd_header]
    return selected


def _is_metadata_label(value: str) -> bool:
    return value.strip().casefold() in {
        "curso",
        "turma",
        "aluno",
        "ano",
        "período",
        "periodo",
    }


def _is_grade_like_invalid_value(value: str) -> bool:
    return bool(re.fullmatch(r"(?:\d[\d.,]*|[\d.,]*\d)", value))


def _should_color_grade(value: str, header: str, academic_term: int) -> bool:
    if header not in GRADE_COLOR_HEADERS:
        return False
    if value in {"", "-", "–", "—"}:
        return False
    if _is_metadata_label(value) or value.casefold() in {"total", "legenda"}:
        return False
    normalized = value.replace(",", ".")
    if not re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?", normalized):
        return False
    try:
        if header == "MFD/CONCEITO":
            threshold = PERIOD_MFD_THRESHOLDS[academic_term]
        else:
            target_header, threshold = PERIOD_NOTE_THRESHOLDS[academic_term]
            if header != target_header:
                return False
        return 0 < float(normalized) < threshold
    except ValueError:
        return False


def _analyze_batch_with_pdfplumber(
    pdf_bytes: bytes, expected_page_count: int
) -> list[tuple[str, list[tuple[float, float, float, float]]]]:
    """Extract ordered text and grade-cell rectangles from every batch page."""
    try:
        with pdfplumber.open(BytesIO(pdf_bytes)) as document:
            if len(document.pages) != expected_page_count:
                raise PdfProcessingError("Unable to analyze all batch pages")
            page_texts = [
                page.extract_text(layout=False) or "" for page in document.pages
            ]
            academic_terms = [
                _extract_academic_period("\n".join(page_texts[index : index + 2])).term
                for index in range(0, len(page_texts), 2)
            ]
            grade_rectangles = _find_low_grade_rectangles(document, academic_terms)
        return list(zip(page_texts, grade_rectangles, strict=True))
    except PdfProcessingError:
        raise
    except Exception as error:
        raise PdfProcessingError("Unable to extract ordered PDF text") from error


def _apply_cell_fill(page: Any, rectangle: tuple[float, float, float, float]) -> None:
    """Add a translucent fill with pypdf, before the existing page content."""
    x0, top, x1, bottom = rectangle
    page_height = float(page.mediabox.height)
    page_y0 = page_height - bottom
    page_y1 = page_height - top
    page_width = float(page.mediabox.width)
    overlay_writer = PdfWriter()
    overlay = overlay_writer.add_blank_page(width=page_width, height=page_height)
    overlay_content = (
        f"q {GRADE_FILL_COLOR[0]} {GRADE_FILL_COLOR[1]} "
        f"{GRADE_FILL_COLOR[2]} rg {x0} {page_y0} "
        f"{x1 - x0} {page_y1 - page_y0} re f Q\n"
    ).encode("ascii")
    content_stream = DecodedStreamObject()
    content_stream.set_data(overlay_content)
    overlay[NameObject("/Contents")] = content_stream
    page.merge_page(overlay, over=False)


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
    actor: AuditActor | None = None,
) -> ReportCardBatch:
    """Persist all individual PDFs and their records, compensating on failure."""
    created = await persist_processed_batches(
        session, (processed,), course, storage_dir=storage_dir, actor=actor
    )
    return created[0]


async def persist_processed_batches(
    session: AsyncSession,
    processed_batches: tuple[ProcessedBatch, ...],
    course: Course,
    storage_dir: Path | None = None,
    actor: AuditActor | None = None,
) -> list[ReportCardBatch]:
    """Persist every class from one uploaded PDF in a single transaction."""
    root = storage_dir or get_storage_dir()
    course_model = cast(Any, ReportCardBatch)
    if not processed_batches:
        raise PdfProcessingError("PDF did not contain any class batches")
    periods = {
        (
            batch.academic_period.course,
            batch.academic_period.year,
            batch.academic_period.term,
        )
        for batch in processed_batches
    }
    if len(periods) != 1:
        raise PdfProcessingError("Processed batches have inconsistent academic data")
    academic_year, academic_term = next(iter(periods))[1:]
    class_names = [batch.academic_period.class_name for batch in processed_batches]
    existing_names = await session.scalars(
        select(course_model.class_name).where(
            course_model.course_id == cast(int, course.id),
            course_model.academic_year == academic_year,
            course_model.academic_term == academic_term,
            course_model.class_name.in_(class_names),
        )
    )
    if list(existing_names):
        if len(processed_batches) == 1:
            raise DuplicateReportCardBatch
        raise DuplicateReportCardBatches

    token = uuid4().hex
    staging_root = root / ".staging" / token
    staged_paths: list[tuple[Path, Path]] = []
    final_paths: list[Path] = []
    batches: list[ReportCardBatch] = []
    staged_items: list[tuple[Path, ProcessedBatch]] = []

    try:
        # Recheck under the transaction immediately before inserts so concurrent
        # uploads still rely on the database uniqueness constraint as a guard.
        for processed in processed_batches:
            academic = processed.academic_period
            batch = ReportCardBatch(
                course_id=cast(int, course.id),
                class_name=academic.class_name,
                academic_year=academic.year,
                academic_term=academic.term,
            )
            session.add(batch)
            batches.append(batch)
        await session.flush()

        for batch_index, (batch, processed) in enumerate(
            zip(batches, processed_batches, strict=True)
        ):
            report_records: list[ReportCard] = []
            academic = processed.academic_period
            if batch.id is None:
                raise RuntimeError("Report-card batch was not assigned an ID")

            if actor is not None:
                await record_event(
                    session,
                    actor=actor,
                    action=AuditAction.BATCH_IMPORT,
                    target_type=AuditTargetType.BATCH,
                    target_id=batch.id,
                    target_label=batch_target_label(
                        course.name,
                        academic.class_name,
                        academic.year,
                        academic.term,
                    ),
                    metadata={
                        "course_id": course.id,
                        "class_name": academic.class_name,
                        "academic_year": academic.year,
                        "academic_term": academic.term,
                        "report_count": len(processed.reports),
                    },
                )

            display_names = _make_display_names(
                [report.student_name for report in processed.reports]
            )
            reports = [
                ReportCard(
                    batch_id=batch.id,
                    student_name=report.student_name,
                    display_name=display_name,
                    storage_key=f".staging/{token}/{batch_index}/{index}.pdf",
                )
                for index, (report, display_name) in enumerate(
                    zip(processed.reports, display_names, strict=True)
                )
            ]
            report_records.extend(reports)
            session.add_all(reports)
            await session.flush()
            for report_record, individual_report in zip(
                report_records, processed.reports, strict=True
            ):
                if report_record.id is None:
                    raise RuntimeError("Report-card record was not assigned an ID")
                storage_key = _make_storage_key(report_record.id)
                report_record.storage_key = storage_key
                final_path = root / storage_key
                staged_path = (
                    staging_root / str(batch_index) / f"{report_record.id}.pdf"
                )
                if individual_report.class_name != batch.class_name:
                    raise RuntimeError("Report class does not match its batch")
                staged_paths.append((staged_path, final_path))
                final_paths.append(final_path)
            staged_items.append((staging_root / str(batch_index), processed))

        await session.flush()

        for staging_dir, processed_for_staging in staged_items:
            await asyncio.to_thread(
                _write_staged_files,
                staging_dir,
                [pair for pair in staged_paths if pair[0].parent == staging_dir],
                processed_for_staging,
            )
        await session.flush()

        await asyncio.to_thread(_move_to_final_storage, staged_paths)
        await session.flush()
        await session.commit()
        return batches
    except IntegrityError as error:
        await session.rollback()
        await asyncio.to_thread(_remove_paths, final_paths, staging_root)
        if _is_duplicate_batch_error(error):
            if len(processed_batches) == 1:
                raise DuplicateReportCardBatch from error
            raise DuplicateReportCardBatches from error
        raise
    except Exception:
        await session.rollback()
        await asyncio.to_thread(_remove_paths, final_paths, staging_root)
        raise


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
    directories: set[Path] = set()
    for staged_path, final_path in staged_paths:
        final_path.parent.mkdir(parents=True, exist_ok=True)
        staged_path.replace(final_path)
        directories.add(staged_path.parent)
        directories.add(staged_path.parent.parent)
    for directory in sorted(
        directories, key=lambda path: len(path.parts), reverse=True
    ):
        if directory.exists() and not any(directory.iterdir()):
            directory.rmdir()


def _remove_paths(paths: list[Path], staging_dir: Path) -> None:
    for path in paths:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)
    shutil.rmtree(staging_dir, ignore_errors=True)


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


def batch_target_label(
    course_name: str, class_name: str, academic_year: int, academic_term: int
) -> str:
    """Build the human-readable snapshot stored for a batch target."""
    return f"{course_name} — {class_name} — {academic_year}/{academic_term}"


async def get_current_academic_period(
    session: AsyncSession,
) -> CurrentAcademicPeriod:
    """Return the configured period or raise when initial setup is incomplete."""
    period = await session.get(CurrentAcademicPeriod, 1)
    if period is None:
        raise CurrentPeriodNotConfigured
    return period


async def set_current_academic_period(
    session: AsyncSession,
    academic_year: int,
    academic_term: int,
    actor: AuditActor | None = None,
) -> CurrentAcademicPeriod:
    """Create or update the single current academic-period setting."""
    period = await session.get(CurrentAcademicPeriod, 1)
    previous = (
        None
        if period is None
        else {
            "academic_year": period.academic_year,
            "academic_term": period.academic_term,
        }
    )
    if period is None:
        period = CurrentAcademicPeriod(
            id=1, academic_year=academic_year, academic_term=academic_term
        )
        session.add(period)
    else:
        period.academic_year = academic_year
        period.academic_term = academic_term

    if actor is not None:
        await record_event(
            session,
            actor=actor,
            action=AuditAction.ACADEMIC_PERIOD_UPDATE,
            target_type=AuditTargetType.ACADEMIC_PERIOD,
            target_id=1,
            target_label=f"{academic_year}/{academic_term}",
            metadata={
                "previous": previous,
                "current": {
                    "academic_year": academic_year,
                    "academic_term": academic_term,
                },
            },
        )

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
    session: AsyncSession,
) -> ReportCardSelectionOptionsData:
    """List every current-period report-card choice available to send."""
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
                password=derive_pdf_password(batch.academic_year, batch.academic_term),
            )
        )
    return batches


async def delete_report_card_batch(
    session: AsyncSession, batch_id: int, actor: AuditActor | None = None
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
    result = ReportCardBatchDeletionData(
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
    if actor is not None:
        await record_event_safely(
            session,
            actor=actor,
            action=AuditAction.BATCH_DELETE,
            target_type=AuditTargetType.BATCH,
            target_id=batch_id,
            target_label=batch_target_label(
                course_name, class_name, academic_year, academic_term
            ),
            result=(
                AuditResult.SUCCESS if deleted and not errors else AuditResult.FAILURE
            ),
            metadata={
                "deleted": deleted,
                "initial_report_card_count": len(initial_reports),
                "deleted_report_card_count": (
                    len(initial_reports) - remaining_report_count
                ),
                "deleted_file_count": deleted_file_count,
                "missing_file_count": missing_file_count,
                "remaining_report_card_count": remaining_report_count,
                "error_count": len(errors),
                "errors": errors,
            },
        )
    return result


async def get_report_card_pdf(
    session: AsyncSession, report_card_id: int
) -> ReportCardPdf:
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
    return ReportCardPdf(
        content=pdf_bytes,
        filename=_make_whatsapp_attachment_filename(report.display_name),
        display_name=report.display_name,
    )


def _remove_report_card_file(path: Path) -> None:
    """Remove one PDF from private storage."""
    path.unlink()
