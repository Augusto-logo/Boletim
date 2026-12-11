from io import BytesIO
from pathlib import Path

import pdfplumber
import pytest
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

from report_cards.schemas import AcademicPeriod
from report_cards.services import (
    AcademicDataMismatch,
    PdfProcessingError,
    _grade_cell_rectangle,
    derive_pdf_password,
    process_batch_pdf,
)

FIXTURE_PDF = Path(__file__).parents[2] / "docs" / "SJIT-Nutrition.pdf"


def test_derived_password_uses_lowercase_prefix() -> None:
    assert derive_pdf_password(2025, 1) == "sje20251"


def _make_synthetic_batch(
    grade_rows: list[tuple[str, ...]],
    *,
    include_second_page: bool = False,
    second_student: bool = False,
    academic_term: int = 1,
) -> bytes:
    output = BytesIO()
    canvas = Canvas(output, pagesize=letter)
    canvas.drawString(
        45,
        750,
        f"Curso: Curso Sintético Período Letivo: 2025/{academic_term} Turma: T1",
    )
    canvas.drawString(45, 700, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
    grade_column_x = (350, 400, 450, 500, 550, 600, 650, 700)
    for x, header in (
        (350, "N1E"),
        (400, "R1E"),
        (450, "NF1"),
        (500, "F1"),
        (550, "N2E"),
        (600, "R2P"),
        (650, "NF2"),
        (700, "F3"),
        (750, "N"),
        (765, "F"),
    ):
        canvas.drawString(x, 650, header)
    row_y = 630
    for row in grade_rows:
        values = row
        if len(values) == 3:
            values = (values[0], "", "", "", values[1], "", "", values[2])
        for x, grade in zip(grade_column_x, values, strict=False):
            if grade:
                canvas.drawString(x, row_y, grade)
        if len(row) == 9 and row[8]:
            canvas.drawString(750, row_y, row[8])
        row_y -= 20
    canvas.drawString(350, 560, "Total")
    if second_student:
        canvas.showPage()
        canvas.drawString(
            45,
            750,
            f"Curso: Curso Sintético Período Letivo: 2025/{academic_term} Turma: T1",
        )
        canvas.drawString(45, 700, "Aluno(a): Outro Aluno Matrícula: 12346")
        for x, header in (
            (450, "NF1"),
            (650, "NF2"),
            (700, "F3"),
            (750, "N"),
            (765, "F"),
        ):
            canvas.drawString(x, 650, header)
        canvas.drawString(450, 630, "6,0")
        canvas.drawString(350, 600, "Total")
    elif include_second_page:
        canvas.showPage()
        canvas.drawString(45, 750, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
        canvas.drawString(
            45,
            735,
            f"Curso: Curso Sintético Período Letivo: 2025/{academic_term} Turma: T1",
        )
        for x, header in (
            (450, "NF1"),
            (650, "NF2"),
            (700, "F3"),
            (750, "N"),
            (765, "F"),
        ):
            canvas.drawString(x, 700, header)
        canvas.drawString(450, 680, "4,5")
        canvas.drawString(350, 660, "Total")
    else:
        canvas.showPage()
        canvas.drawString(
            45,
            750,
            f"Curso: Curso Sintético Período Letivo: 2025/{academic_term} Turma: T1",
        )
        canvas.drawString(45, 735, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
        for x, header in (
            (450, "NF1"),
            (650, "NF2"),
            (700, "F3"),
            (750, "MD"),
            (780, "Conceito"),
        ):
            canvas.drawString(x, 700, header)
        canvas.drawString(450, 680, "5,9")
        canvas.drawString(350, 660, "Total")
    canvas.save()
    return output.getvalue()


@pytest.mark.skipif(
    not FIXTURE_PDF.exists(), reason="local institutional PDF unavailable"
)
def test_processes_institutional_fixture() -> None:
    result = process_batch_pdf(FIXTURE_PDF.read_bytes())

    assert result.academic_period.course == "Agrimensura"
    assert result.academic_period.class_name == "I1SJITAGM1"
    assert result.academic_period.year == 2025
    assert result.academic_period.term == 1
    assert len(result.reports) == 41
    assert result.reports[0].student_name == "Alanys Coelho Almeida"
    assert result.reports[-1].student_name
    reader = PdfReader(BytesIO(result.reports[0].pdf_bytes))
    assert reader.is_encrypted
    assert reader.decrypt("sje20251")
    assert len(reader.pages) == 2


def test_rejects_empty_non_pdf_and_odd_page_count() -> None:
    with pytest.raises(PdfProcessingError, match="empty"):
        process_batch_pdf(b"")
    with pytest.raises(PdfProcessingError, match="not a PDF"):
        process_batch_pdf(b"plain text")

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    output = BytesIO()
    writer.write(output)
    with pytest.raises(PdfProcessingError, match="even number"):
        process_batch_pdf(output.getvalue())


def test_rejects_pdf_without_recognizable_grade_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from report_cards import services

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_blank_page(width=612, height=792)
    output = BytesIO()
    writer.write(output)
    monkeypatch.setattr(
        services,
        "PdfReader",
        lambda _source, strict: _EmptyTextReader(),
    )
    monkeypatch.setattr(
        services,
        "_extract_academic_period",
        lambda _text: AcademicPeriod("Curso", "Turma", 2025, 1),
    )
    with pytest.raises(PdfProcessingError, match="grade table"):
        process_batch_pdf(output.getvalue())


@pytest.mark.parametrize(
    ("grade", "should_color", "column"),
    [
        ("0,0", False, "NF1"),
        ("4,9", True, "NF1"),
        ("5.0", True, "NF1"),
        ("5,8", True, "NF1"),
        ("5,9", False, "NF1"),
        ("6.0", False, "NF1"),
        ("-", False, "NF1"),
        ("4,9", False, "N1E"),
        ("4,9", False, "R1E"),
        ("4,9", False, "N2E"),
        ("4,9", False, "R2P"),
        ("4,9", False, "N3"),
        ("4,9", False, "F1"),
        ("4,9", False, "F2"),
        ("4,9", True, "NF2"),
        ("4,9", True, "F3"),
        ("4,9", True, "MFD/Conceito"),
    ],
)
def test_colors_only_valid_low_grades(
    grade: str, should_color: bool, column: str
) -> None:
    headers = (
        "N1E",
        "R1E",
        "NF1",
        "F1",
        "N2E",
        "R2P",
        "NF2",
        "F3",
        "MFD/Conceito",
    )
    value_map = {
        "N1E": "6,0",
        "R1E": "6,0",
        "NF1": "6,0",
        "F1": "6,0",
        "N2E": "6,0",
        "R2P": "6,0",
        "NF2": "6,0",
        "F3": "6,0",
        "MFD/Conceito": "6,0",
    }
    value_map[column] = grade
    row = tuple(value_map[header] for header in headers)
    processed = process_batch_pdf(_make_synthetic_batch([row]))
    reader = PdfReader(BytesIO(processed.reports[0].pdf_bytes))
    assert reader.decrypt("sje20251")
    page_content = reader.pages[0].get_contents()
    assert page_content is not None
    has_fill = b"1 0.8 0.8 rg" in page_content.get_data()
    assert has_fill is should_color


def test_color_fill_is_inset_five_percent_from_each_cell_side() -> None:
    class Page:
        width = 200.0
        height = 100.0

    rectangle = _grade_cell_rectangle(
        Page(),
        {"x0": 80.0, "x1": 90.0, "top": 30.0, "bottom": 40.0},
    )

    assert rectangle == pytest.approx((66.1, 27.0, 103.9, 43.0))


@pytest.mark.skipif(
    not Path(__file__).parents[2].joinpath("SJIT-Nutrition-1-2.pdf").exists(),
    reason="user-provided single-student fixture unavailable",
)
def test_colors_biology_nf1_grade_inside_detected_cell() -> None:
    fixture = Path(__file__).parents[2] / "SJIT-Nutrition-1-2.pdf"
    original = fixture.read_bytes()
    with pdfplumber.open(BytesIO(original)) as pdf:
        page = pdf.pages[0]
        words = page.extract_words()
        biology = next(word for word in words if word["text"] == "BIOLOGIA")
        grade = next(
            word
            for word in words
            if word["text"] == "3,9"
            and word["top"] == biology["top"]
            and 480 < word["x0"] < 515
        )
        rectangle = _grade_cell_rectangle(page, grade)

    assert rectangle[0] < grade["x0"] < grade["x1"] < rectangle[2]

    processed = process_batch_pdf(original)
    assert len(processed.reports) == 1
    reader = PdfReader(BytesIO(processed.reports[0].pdf_bytes))
    assert reader.decrypt("sje20251")
    page_content = reader.pages[0].get_contents()
    assert page_content is not None
    content = page_content.get_data()
    assert b"1 0.8 0.8 rg" in content
    assert b"1 0.8 0.8 rg" in content


def test_colors_continued_table_with_repeated_header_on_second_page() -> None:
    processed = process_batch_pdf(
        _make_synthetic_batch([("6,0", "6,0", "6,0")], include_second_page=True)
    )
    reader = PdfReader(BytesIO(processed.reports[0].pdf_bytes))
    assert reader.decrypt("sje20251")
    page_content = reader.pages[1].get_contents()
    assert page_content is not None
    assert b"1 0.8 0.8 rg" in page_content.get_data()


def test_accepts_legend_page_as_second_page_of_student_pair() -> None:
    output = BytesIO()
    canvas = Canvas(output, pagesize=letter)
    canvas.drawString(
        45, 750, "Curso: Curso Sintético Período Letivo: 2025/1 Turma: T1"
    )
    canvas.drawString(45, 700, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
    for x, header in (
        (450, "NF1"),
        (650, "NF2"),
        (700, "F3"),
        (750, "N"),
        (765, "F"),
    ):
        canvas.drawString(x, 650, header)
    canvas.drawString(450, 630, "4,9")
    canvas.drawString(350, 600, "Total")
    canvas.showPage()
    canvas.drawString(45, 700, "N1E, N2E e N3E: Notas das etapas 1, 2 e 3")
    canvas.drawString(400, 650, "Legenda das notas")
    canvas.save()

    processed = process_batch_pdf(output.getvalue())
    assert len(processed.reports) == 1
    reader = PdfReader(BytesIO(processed.reports[0].pdf_bytes))
    assert reader.decrypt("sje20251")
    assert len(reader.pages) == 2


def test_rejects_table_missing_one_of_the_grade_headers() -> None:
    output = BytesIO()
    canvas = Canvas(output, pagesize=letter)
    canvas.drawString(
        45, 750, "Curso: Curso Sintético Período Letivo: 2025/1 Turma: T1"
    )
    canvas.drawString(45, 700, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
    for x, header in ((450, "NF1"), (650, "NF2")):
        canvas.drawString(x, 650, header)
    canvas.showPage()
    canvas.drawString(45, 750, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
    canvas.save()

    with pytest.raises(PdfProcessingError, match="grade table header"):
        process_batch_pdf(output.getvalue())


def test_rejects_lot_when_later_student_page_lacks_grade_table() -> None:
    output = BytesIO()
    canvas = Canvas(output, pagesize=letter)
    for page_number in range(4):
        if page_number in {0, 2}:
            canvas.drawString(
                45, 750, "Curso: Curso Sintético Período Letivo: 2025/1 Turma: T1"
            )
        canvas.drawString(45, 700, "Aluno(a): Exemplo de Aluno Matrícula: 12345")
        if page_number % 2 == 0:
            for x, header in (
                (450, "NF1"),
                (650, "NF2"),
                (700, "F3"),
                (750, "N"),
                (765, "F"),
            ):
                canvas.drawString(x, 650, header)
        canvas.showPage()
    canvas.save()

    with pytest.raises(PdfProcessingError, match="grade table header"):
        process_batch_pdf(output.getvalue())


class _EmptyTextReader:
    is_encrypted = False

    def __init__(self) -> None:
        self.pages = [_EmptyTextPage(), _EmptyTextPage()]


class _EmptyTextPage:
    def extract_text(self) -> str:
        return ""


def test_rejects_mismatched_academic_data(monkeypatch: pytest.MonkeyPatch) -> None:
    from report_cards import services

    periods = iter(
        [
            AcademicPeriod("Curso A", "T1", 2025, 1),
            AcademicPeriod("Curso B", "T1", 2025, 1),
        ]
    )

    monkeypatch.setattr(
        services, "_extract_academic_period", lambda _text: next(periods)
    )
    with pytest.raises(AcademicDataMismatch):
        process_batch_pdf(
            _make_synthetic_batch([("6,0", "6,0", "6,0")], second_student=True)
        )
