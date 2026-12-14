"""Constants and parsing expressions for report-card documents."""

import os
import re
from pathlib import Path

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
DEFAULT_STORAGE_DIR = Path("/data/report-cards")


def get_storage_dir() -> Path:
    """Return the configured private report-card storage directory."""
    return Path(os.getenv("REPORT_CARD_STORAGE_DIR", str(DEFAULT_STORAGE_DIR)))


ACADEMIC_DATA_PATTERN = re.compile(
    r"Curso:\s*(?P<course>.+?)"
    r"(?=\s+(?:Frequência:|Coef\.|Período\s+Letivo:))"
    r".*?Período\s+Letivo:\s*(?P<year>\d{4})/(?P<term>[1-3])\s+.*?"
    r"Turma:\s*(?P<class_name>\S+)",
    re.IGNORECASE | re.DOTALL,
)
STUDENT_NAME_PATTERN = re.compile(r"Aluno\(a\):\s*(?P<name>.+?)\s+Matrícula:")
