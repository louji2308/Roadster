"""Builds the generated DPR package that the UI end-to-end tests upload.

Every page is drawn here from fixed text. No sample or public document is read. Usage:
uv run python tools/make_ui_package.py <output.zip>
"""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _cost_workbook() -> bytes:
    """A one-row cost workbook whose recorded amount (12) does not equal quantity x rate (2 x 5)."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "BOQ"
    sheet.append(["Item code", "Quantity", "Rate", "Amount"])
    sheet.append(["E2E-EW-01", 2, 5, 12])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _pdf(lines: list[str], pages: int) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    for _ in range(pages):
        y = A4[1] - 72
        for line in lines:
            pdf.drawString(72, y, line)
            y -= 18
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def build(output: Path) -> None:
    members = {
        "dpr/report.pdf": _pdf(
            ["Generated test package - design report", "Chainage limits 0+000 to 5+000", "Project length (km) 4.999"],
            2,
        ),
        "dpr/schedule_b.pdf": _pdf(["Generated test package - Schedule B", "Item 1 Earthworks 1200.00 m3"], 1),
        "dpr/annex.pdf": _pdf(["Generated test package - annex"], 1),
        "dpr/cost.xlsx": _cost_workbook(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])


if __name__ == "__main__":
    build(Path(sys.argv[1]))
