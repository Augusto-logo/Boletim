"""Grade-cell highlighting for the supported institutional PDF layout."""

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from pypdf import PdfReader
from pypdf._page import PageObject
from pypdf.generic import ContentStream, FloatObject


class GradeHighlightError(ValueError):
    """Raised when the supported grade table cannot be read safely."""


@dataclass(frozen=True)
class CellRectangle:
    """A PDF-space rectangle to fill behind a grade cell."""

    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class _GradeColumn:
    name: str
    text_operator_x_min: float
    text_operator_x_max: float
    text_chunk_index: int
    cell_left_x: float


# These anchors belong to the supported SUAP template in docs/SJIT-Nutrition.pdf.
# They identify the three text-showing operations that contain N1E, N2E, and N3.
_GRADE_COLUMNS = (
    _GradeColumn("N1E", 410.0, 415.0, 2, 486.465),
    _GradeColumn("N2E", 568.0, 574.0, 1, 582.465),
    _GradeColumn("N3", 681.0, 686.0, 0, 678.465),
)
_GRADE_ROW_ID = re.compile(r"^\s*(?P<id>\d{3,})\s+")
_GRADE_VALUE = re.compile(r"\d+(?:[,.]\d+)?\Z")
_LOWER_GRADE_BOUND = Decimal("0.0")
_UPPER_GRADE_BOUND = Decimal("5.9")
_SUPPORTED_PAGE_WIDTH = 841.0
_SUPPORTED_PAGE_HEIGHT = 595.0


def find_low_grade_cells(
    page: PageObject, reader: PdfReader
) -> tuple[CellRectangle, ...]:
    """Return filled-cell rectangles for grades strictly between 0 and 5.9."""
    if (
        abs(float(page.mediabox.width) - _SUPPORTED_PAGE_WIDTH) > 0.5
        or abs(float(page.mediabox.height) - _SUPPORTED_PAGE_HEIGHT) > 0.5
    ):
        raise GradeHighlightError("Unsupported report-card page dimensions")

    page_text = page.extract_text() or ""
    if not all(label in page_text for label in ("N1E", "N2E")) or not re.search(
        r"\bN3\b", page_text
    ):
        raise GradeHighlightError("Unsupported report-card grade table")

    student_rows: dict[float, str] = {}
    row_values: dict[float, dict[str, str]] = {}

    def record_student_row(
        text: str,
        current_matrix: Any,
        text_matrix: Any,
        _font_dictionary: Any,
        _font_size: Any,
    ) -> None:
        match = _GRADE_ROW_ID.match(text)
        if match is None:
            return
        x, y = _transform_origin(text_matrix, current_matrix)
        if x > 50 or not 40 < y < 340:
            return
        row_key = round(y, 1)
        row_id = match.group("id")
        existing_row_id = student_rows.get(row_key)
        if existing_row_id is not None and existing_row_id != row_id:
            raise GradeHighlightError("Student rows share a table position")
        student_rows[row_key] = row_id

    def record_grade_text(
        operator: Any,
        operands: Any,
        current_matrix: Any,
        text_matrix: Any,
    ) -> None:
        if operator != b"TJ" or not operands:
            return
        x, y = _transform_origin(text_matrix, current_matrix)
        if not 40 < y < 340:
            return
        column = next(
            (
                item
                for item in _GRADE_COLUMNS
                if item.text_operator_x_min <= x <= item.text_operator_x_max
            ),
            None,
        )
        if column is None:
            return

        chunks = _split_text_array(operands[0])
        if column.text_chunk_index >= len(chunks):
            raise GradeHighlightError(
                f"Unable to locate the {column.name} cell in the grade table"
            )
        row_key = round(y, 1)
        values = row_values.setdefault(row_key, {})
        if column.name in values:
            raise GradeHighlightError(
                f"The {column.name} cell appears more than once in a table row"
            )
        values[column.name] = chunks[column.text_chunk_index].strip()

    page.extract_text(
        visitor_text=record_student_row,
        visitor_operand_before=record_grade_text,
    )
    if not student_rows:
        raise GradeHighlightError("No student rows found in the grade table")

    content = page.get_contents()
    if content is None:
        raise GradeHighlightError("The report-card page has no drawing content")
    operations = ContentStream(content, reader).operations

    rectangles: list[CellRectangle] = []
    for row_y, row_id in student_rows.items():
        values = row_values.get(row_y, {})
        for column in _GRADE_COLUMNS:
            if column.name not in values:
                raise GradeHighlightError(
                    f"Unable to locate the {column.name} cell for table row {row_id}"
                )
            raw_value = values[column.name]
            if raw_value in ("", "-"):
                continue
            if _GRADE_VALUE.fullmatch(raw_value) is None:
                raise GradeHighlightError(
                    f"Unable to read the {column.name} grade for table row {row_id}"
                )
            try:
                grade = Decimal(raw_value.replace(",", "."))
            except InvalidOperation as error:
                raise GradeHighlightError(
                    f"Unable to read the {column.name} grade for table row {row_id}"
                ) from error
            if _LOWER_GRADE_BOUND < grade < _UPPER_GRADE_BOUND:
                rectangles.append(_cell_rectangle(operations, column, row_y, row_id))

    return tuple(rectangles)


def prepend_cell_fills(page: PageObject, rectangles: tuple[CellRectangle, ...]) -> None:
    """Embed pale-red fills before the page's original text and table lines."""
    if not rectangles:
        return
    content = page.get_contents()
    if content is None:
        raise GradeHighlightError("The report-card page has no drawing content")

    fill_operations: list[tuple[list[Any], bytes]] = [
        ([], b"q"),
        ([FloatObject(1.0), FloatObject(0.82), FloatObject(0.82)], b"rg"),
    ]
    for rectangle in rectangles:
        fill_operations.extend(
            (
                (
                    [
                        FloatObject(rectangle.x),
                        FloatObject(rectangle.y),
                        FloatObject(rectangle.width),
                        FloatObject(rectangle.height),
                    ],
                    b"re",
                ),
                ([], b"f"),
            )
        )
    fill_operations.append(([], b"Q"))
    content.operations = fill_operations + content.operations
    page.replace_contents(content)


def _split_text_array(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple)):
        raise GradeHighlightError("Unsupported grade-table text encoding")
    chunks = [""]
    for value in values:
        if isinstance(value, (int, float, Decimal)):
            if abs(float(value)) >= 1000:
                chunks.append("")
        elif isinstance(value, bytes):
            chunks[-1] += value.decode("latin-1")
        elif isinstance(value, str):
            chunks[-1] += value
        else:
            raise GradeHighlightError("Unsupported grade-table text encoding")
    return chunks


def _transform_origin(text_matrix: Any, current_matrix: Any) -> tuple[float, float]:
    """Combine the PDF text and current transformation matrices."""
    x = (
        float(text_matrix[4]) * float(current_matrix[0])
        + float(text_matrix[5]) * float(current_matrix[2])
        + float(current_matrix[4])
    )
    y = (
        float(text_matrix[4]) * float(current_matrix[1])
        + float(text_matrix[5]) * float(current_matrix[3])
        + float(current_matrix[5])
    )
    return x, y


def _cell_rectangle(
    operations: list[tuple[Any, bytes]],
    column: _GradeColumn,
    row_y: float,
    row_id: str,
) -> CellRectangle:
    vertical_edges: list[tuple[float, float, float]] = []
    for operands, operator in operations:
        if operator != b"re" or len(operands) != 4:
            continue
        x, y, width, height = (float(value) for value in operands)
        if (
            abs(x - column.cell_left_x) < 0.02
            and 0.7 <= width <= 0.8
            and 10 < height < 30
            and y - 0.5 <= row_y <= y + height + 0.5
        ):
            vertical_edges.append((x, y, height))

    if not vertical_edges:
        raise GradeHighlightError(
            f"Unable to locate the {column.name} cell borders for table row {row_id}"
        )
    left_x, bottom_y, cell_height = min(
        vertical_edges,
        key=lambda edge: abs((edge[1] + edge[2] / 2) - row_y),
    )
    right_edges = [
        float(operands[0])
        for operands, operator in operations
        if operator == b"re"
        and len(operands) == 4
        and 0.7 <= float(operands[2]) <= 0.8
        and 10 < float(operands[3]) < 30
        and abs(float(operands[1]) - bottom_y) < 0.02
        and abs(float(operands[3]) - cell_height) < 0.02
        and float(operands[0]) > left_x + 1
    ]
    if not right_edges:
        raise GradeHighlightError(
            f"Unable to locate the {column.name} cell borders for table row {row_id}"
        )
    right_x = min(right_edges)

    inset = 0.75
    return CellRectangle(
        x=left_x + inset,
        y=bottom_y + inset,
        width=right_x - left_x - inset,
        height=cell_height - 2 * inset,
    )
