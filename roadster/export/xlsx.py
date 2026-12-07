"""Review workbook as .xlsx (openpyxl): the findings with their evidence, and the coverage.

Every sheet starts with the machine-generated line, so a copied sheet keeps its label.
"""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from roadster.export.model import EMPTY_LINE, MACHINE_LINE, NOT_AN_APPROVAL, ExportContext

FINDING_HEADERS = (
    "Finding",
    "Rule",
    "Family",
    "Severity",
    "Verdict",
    "Confidence",
    "Values",
    "Observation",
    "Governing source",
    "Suggested action",
    "Evidence A",
    "Evidence B",
    "Review status",
)
FINDING_WIDTHS = (16, 12, 22, 11, 16, 11, 26, 60, 28, 50, 42, 42, 14)
COVERAGE_HEADERS = ("Rule", "Eligible", "Checked", "Unassessed", "Reviewed")


def _head(sheet: Worksheet, context: ExportContext) -> None:
    sheet.append([MACHINE_LINE])
    sheet["A1"].font = Font(bold=True)
    sheet.append([f"Project {context.project_code} \u00b7 data mode {context.mode}"])
    sheet.append([NOT_AN_APPROVAL])
    if context.synthetic:
        sheet.append(["SYNTHETIC: illustrative data, not a project record."])
    sheet.append([])


def _header_row(sheet: Worksheet, headers: tuple[str, ...]) -> None:
    sheet.append(list(headers))
    for cell in sheet[sheet.max_row]:
        cell.font = Font(bold=True)
    sheet.freeze_panes = sheet.cell(row=sheet.max_row + 1, column=1)


def build_workbook_xlsx(context: ExportContext) -> bytes:
    workbook = Workbook()
    findings = workbook.active
    if findings is None:
        findings = workbook.create_sheet()
    findings.title = "Findings"
    _head(findings, context)
    _header_row(findings, FINDING_HEADERS)
    if not context.rows:
        findings.append([EMPTY_LINE])
    for row in context.rows:
        findings.append(
            [
                row.finding_id,
                row.rule_id,
                row.family,
                row.severity,
                row.verdict,
                row.confidence,
                row.values,
                row.observation,
                row.governing_source,
                row.suggested_action,
                row.evidence_a,
                row.evidence_b,
                row.review_status,
            ]
        )
    for index, width in enumerate(FINDING_WIDTHS, start=1):
        findings.column_dimensions[findings.cell(row=1, column=index).column_letter].width = width

    coverage = workbook.create_sheet("Coverage")
    _head(coverage, context)
    _header_row(coverage, COVERAGE_HEADERS)
    if not context.coverage:
        coverage.append(["no rule was assessed in this run"])
    for line in context.coverage:
        coverage.append([line.rule_id, line.eligible, line.checked, line.unassessed, line.reviewed])

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
