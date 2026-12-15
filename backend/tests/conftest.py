from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).parents[2] / "examples"
PDF_FIXTURES = {
    "requires_lote_pdf": EXAMPLES_DIR / "lote1.pdf",
    "requires_lote2_pdf": EXAMPLES_DIR / "lote2.pdf",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Skip fixture-dependent tests when the local PDF is unavailable."""
    for item in items:
        for marker, path in PDF_FIXTURES.items():
            if marker in item.keywords and not path.exists():
                item.add_marker(pytest.mark.skip(reason=f"{path} ausente"))
