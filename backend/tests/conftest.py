from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).parents[2] / "examples"
LOT1_PDF = EXAMPLES_DIR / "lote1.pdf"
LOT2_PDF = EXAMPLES_DIR / "lote2.pdf"


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Skip fixture-dependent tests when the local PDF is unavailable."""
    for item in items:
        if "requires_lote_pdf" in item.keywords and not LOT1_PDF.exists():
            item.add_marker(pytest.mark.skip(reason=f"{LOT1_PDF} ausente"))
        if "requires_lote2_pdf" in item.keywords and not LOT2_PDF.exists():
            item.add_marker(pytest.mark.skip(reason=f"{LOT2_PDF} ausente"))
