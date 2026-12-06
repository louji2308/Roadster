"""Review workbook as .xlsx via openpyxl. Every sheet carries the machine-generated mark."""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Font

from roadster.export.rows import FINDING_HEADERS, MACHINE_LINE, MODE, SYNTHETIC_FINDINGS


def build_workbook_xlsx(findings: list[dict[str, str]] | None = None) -> bytes:
    rows = findings if findings is not None else SYNTHETIC_FINDINGS
    workbook = Workbook()
    findings_sheet = workbook.active
    if findings_sheet is None:
        findings_sheet = workbook.create_sheet()
    findings_sheet.title = "Findings"
    findings_sheet.append([MACHINE_LINE, f"mode={MODE}"])
    findings_sheet["A1"].font = Font(bold=True)
    findings_sheet.append(FINDING_HEADERS)
    for cell in findings_sheet[2]:
        cell.font = Font(bold=True)
    for row in rows:
        findings_sheet.append([row[header] for header in FINDING_HEADERS])
    for column, width in zip("ABCDEFG", (14, 16, 12, 18, 12, 60, 14), strict=True):
        findings_sheet.column_dimensions[column].width = width

    coverage_sheet = workbook.create_sheet("Coverage")
    coverage_sheet.append([MACHINE_LINE, f"mode={MODE}"])
    coverage_sheet.append(["rule_id", "findings_listed"])
    for rule_id in sorted({row["rule_id"] for row in rows}):
        coverage_sheet.append([rule_id, sum(1 for row in rows if row["rule_id"] == rule_id)])

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
