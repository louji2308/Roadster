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
from reportlab.lib.colors import black
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle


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


def _pdf(lines: list[str], pages: int, *, structure_rows: tuple[tuple[str, ...], ...] = ()) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    for index in range(pages):
        y = A4[1] - 72
        for line in lines:
            pdf.drawString(72, y, line)
            y -= 18
        if index == 0 and structure_rows:
            table = Table(
                [("Structure Code", "Structure Type", "Chainage", "Span (m)"), *structure_rows],
                colWidths=[108, 108, 108, 108],
                rowHeights=22,
            )
            table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, black)]))
            _, height = table.wrapOn(pdf, A4[0] - 144, y)
            table.drawOn(pdf, 72, y - height - 18)
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def build(output: Path) -> None:
    bridge = ("BR-02", "Bridge", "0+500", "12")
    members = {
        "dpr/report.pdf": _pdf(
            ["Generated test package - design report", "Chainage limits 0+000 to 5+000", "Project length (km) 4.999"],
            2,
            structure_rows=(bridge, ("", "", "unreadable", "")),
        ),
        "dpr/schedule_b.pdf": _pdf(
            ["Generated test package - Schedule B", "Item 1 Earthworks 1200.00 m3"], 1,
            structure_rows=(bridge, ("BR-03", "Bridge", "0+900", "18")),
        ),
        "dpr/annex.pdf": _pdf(["Generated test package - annex"], 1),
        "dpr/cost.xlsx": _cost_workbook(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])


if __name__ == "__main__":
    build(Path(sys.argv[1]))
