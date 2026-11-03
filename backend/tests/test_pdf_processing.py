from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from report_cards.schemas import AcademicPeriod
from report_cards.services import (
    AcademicDataMismatch,
    PdfProcessingError,
    process_batch_pdf,
)

FIXTURE_PDF = Path(__file__).parents[2] / "docs" / "SJIT-Nutrition.pdf"


def test_processes_institutional_fixture() -> None:
    result = process_batch_pdf(FIXTURE_PDF.read_bytes())

    assert result.academic_period.course == "Agrimensura"
    assert result.academic_period.class_name == "I1SJITAGM1"
    assert result.academic_period.year == 2025
    assert result.academic_period.term == 1
    assert len(result.reports) == 41
    assert result.reports[0].student_name == "Alanys Coelho Almeida"
    assert result.reports[-1].student_name
    assert len(PdfReader(BytesIO(result.reports[0].pdf_bytes)).pages) == 2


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
        process_batch_pdf(FIXTURE_PDF.read_bytes())
