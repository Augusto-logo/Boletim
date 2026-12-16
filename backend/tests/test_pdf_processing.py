from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pdfplumber
import pytest
from pypdf import PdfReader

from report_cards.schemas import ProcessedBatch
from report_cards.services import (
    _find_grade_headers,
    _find_low_grade_rectangles,
    _grade_cell_rectangle,
    _select_header_row,
    _should_color_grade,
    derive_pdf_password,
    process_batch_pdf,
)
from report_cards.utils import ACADEMIC_DATA_PATTERN, STUDENT_NAME_PATTERN

EXAMPLES_DIR = Path(__file__).parents[2] / "examples"
LOT_PDF = EXAMPLES_DIR / "lote1.pdf"
LOT2_PDF = EXAMPLES_DIR / "lote2.pdf"
SINGLE_PDF = EXAMPLES_DIR / "single_pdf.pdf"


def test_derived_password_uses_lowercase_prefix() -> None:
    assert derive_pdf_password(2025, 1) == "sje20251"


@pytest.mark.parametrize(
    ("term", "header", "value", "expected"),
    [
        (1, "NF1", "17.99", True),
        (1, "NF1", "18", False),
        (1, "NF2", "5", False),
        (1, "MFD/CONCEITO", "17,99", True),
        (1, "MFD/CONCEITO", "0", False),
        (2, "NF2", "20.99", True),
        (2, "NF2", "21", False),
        (2, "MFD/CONCEITO", "38.99", True),
        (2, "MFD/CONCEITO", "39", False),
        (3, "N3", "20.99", True),
        (3, "N3", "21", False),
        (3, "F3", "10", False),
        (3, "MFD/CONCEITO", "59.99", True),
        (3, "MFD/CONCEITO", "60", False),
    ],
)
def test_grade_color_thresholds_follow_academic_term(
    term: int, header: str, value: str, expected: bool
) -> None:
    assert _should_color_grade(value, header, term) is expected


@pytest.mark.requires_lote_pdf
def test_processes_lote_fixture() -> None:
    result = process_batch_pdf(LOT_PDF.read_bytes())[0]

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


@pytest.mark.requires_lote_pdf
def test_colors_low_grade_in_lote_fixture() -> None:
    original = LOT_PDF.read_bytes()
    with pdfplumber.open(BytesIO(original)) as document:
        page = document.pages[0]
        words = page.extract_words()
        grade = next(word for word in words if word["text"].replace(",", ".") == "3.9")
        rectangle = _grade_cell_rectangle(page, grade)

    assert rectangle[0] < grade["x0"] < grade["x1"] < rectangle[2]
    processed = process_batch_pdf(original)[0]
    reader = PdfReader(BytesIO(processed.reports[0].pdf_bytes))
    assert reader.decrypt("sje20251")
    report_text = reader.pages[0].extract_text() or ""
    assert grade["text"] in report_text
    page_content = reader.pages[0].get_contents()
    assert page_content is not None
    assert b"1 0.8 0.8 rg" in page_content.get_data()


def test_mfd_color_uses_its_column_and_skips_naf() -> None:
    with pdfplumber.open(SINGLE_PDF) as document:
        page = document.pages[0]
        words = page.extract_words()
        headers = _select_header_row(_find_grade_headers(words))
        header_x = {header: x for header, x, _ in headers}
        naf = next(word for word in words if word["text"].strip().casefold() == "naf")
        naf_center_x = (naf["x0"] + naf["x1"]) / 2
        rectangles_by_page = _find_low_grade_rectangles(document, [1])

    assert "MFD/CONCEITO" in header_x
    assert "NF1" in header_x
    assert len(rectangles_by_page) == 2
    for rectangles in rectangles_by_page:
        rectangle_centers = [(x0 + x1) / 2 for x0, _, x1, _ in rectangles]
        assert any(abs(center - header_x["NF1"]) <= 20 for center in rectangle_centers)
        assert any(
            abs(center - header_x["MFD/CONCEITO"]) <= 20 for center in rectangle_centers
        )
        assert all(abs(center - naf_center_x) > 20 for center in rectangle_centers)


@pytest.mark.requires_lote2_pdf
def test_processes_multi_class_lote_fixture() -> None:
    result = process_batch_pdf(LOT2_PDF.read_bytes())
    texts = [page.extract_text() or "" for page in PdfReader(LOT2_PDF).pages]

    assert len(result) == 6
    assert all(isinstance(batch, ProcessedBatch) for batch in result)
    assert all(
        batch.academic_period.course == "Nutrição e Dietética"
        and batch.academic_period.year == 2025
        and batch.academic_period.term == 1
        for batch in result
    )
    assert sum(len(batch.reports) for batch in result) == 205
    expected_by_class = {
        "I1SJITNDI1": 35,
        "I1SJITNDI2": 35,
        "I2SJITNDI1": 35,
        "I2SJITNDI2": 33,
        "I3SJITNDI1": 35,
        "I3SJITNDI2": 32,
    }
    assert {
        batch.academic_period.class_name: len(batch.reports) for batch in result
    } == expected_by_class
    # The fixture deliberately interleaves classes, rather than grouping them
    # into adjacent page ranges.
    class_counts = dict(expected_by_class)
    class_sequence = [
        match.group("class_name")
        for index in range(0, len(texts), 2)
        if (match := ACADEMIC_DATA_PATTERN.search("\n".join(texts[index : index + 2])))
        is not None
    ]
    assert {name: class_sequence.count(name) for name in class_counts} == class_counts
    assert any(
        class_sequence[index] != class_sequence[index - 1]
        and class_sequence[index + 1] == class_sequence[index - 1]
        for index in range(1, len(class_sequence) - 1)
    )
    original_names = [
        match.group("name")
        for index in range(0, len(texts), 2)
        if (match := STUDENT_NAME_PATTERN.search("\n".join(texts[index : index + 2])))
        is not None
    ]
    processed_by_name = {
        report.student_name: report for batch in result for report in batch.reports
    }
    assert set(processed_by_name) == set(original_names)


@pytest.mark.requires_lote2_pdf
def test_reuses_single_pdfplumber_open_for_batch_analysis() -> None:
    from report_cards import services

    open_count = 0
    original_find = services._find_low_grade_rectangles

    def count_document(
        document: object,
        academic_terms: list[int],
    ) -> list[list[tuple[float, float, float, float]]]:
        nonlocal open_count
        open_count += 1
        return original_find(document, academic_terms)  # type: ignore[arg-type]

    with patch.object(services, "_find_low_grade_rectangles", count_document):
        result = process_batch_pdf(LOT2_PDF.read_bytes())

    assert len(result) == 6
    assert sum(len(batch.reports) for batch in result) == 205
    assert open_count == 1


@pytest.mark.requires_lote_pdf
def test_rejects_course_or_period_mismatch_within_pairs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from report_cards import services

    original_extract = services._extract_academic_period
    calls = 0

    def mismatching_extract(text: str) -> object:
        nonlocal calls
        calls += 1
        period = original_extract(text)
        if calls == 2:
            return period.__class__(
                period.course, period.class_name, period.year + 1, period.term
            )
        return period

    monkeypatch.setattr(services, "_extract_academic_period", mismatching_extract)
    with pytest.raises(services.AcademicDataMismatch):
        process_batch_pdf(LOT_PDF.read_bytes())
