"""Synthetic institutional batch PDFs shared by report-card tests."""

from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas


def make_synthetic_batch(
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
