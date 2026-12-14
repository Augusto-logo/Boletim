from io import BytesIO
from pathlib import Path

import pdfplumber
import pytest
from pypdf import PdfReader

from report_cards.services import (
    _grade_cell_rectangle,
    derive_pdf_password,
    process_batch_pdf,
)

LOT_PDF = Path(__file__).parents[2] / "lote.pdf"
pytestmark = pytest.mark.requires_lote_pdf


def test_derived_password_uses_lowercase_prefix() -> None:
    assert derive_pdf_password(2025, 1) == "sje20251"


def test_processes_lote_fixture() -> None:
    result = process_batch_pdf(LOT_PDF.read_bytes())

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


def test_colors_low_grade_in_lote_fixture() -> None:
    original = LOT_PDF.read_bytes()
    with pdfplumber.open(BytesIO(original)) as document:
        page = document.pages[0]
        words = page.extract_words()
        grade = next(word for word in words if word["text"].replace(",", ".") == "3.9")
        rectangle = _grade_cell_rectangle(page, grade)

    assert rectangle[0] < grade["x0"] < grade["x1"] < rectangle[2]
    processed = process_batch_pdf(original)
    reader = PdfReader(BytesIO(processed.reports[0].pdf_bytes))
    assert reader.decrypt("sje20251")
    report_text = reader.pages[0].extract_text() or ""
    assert grade["text"] in report_text
    page_content = reader.pages[0].get_contents()
    assert page_content is not None
    assert b"1 0.8 0.8 rg" in page_content.get_data()
