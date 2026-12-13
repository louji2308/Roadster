"""Review workbook as .xlsx (openpyxl): the findings with their evidence, the coverage, and the run record.

Every sheet starts with the machine-generated line, and every finding row carries it in its own
column, so a copied row keeps its label.
"""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.cell.cell import Cell
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from roadster.export.model import (
    EMPTY_LINE,
    MACHINE_LINE,
    NOT_AN_APPROVAL,
    ExportContext,
    run_record_lines,
)

FINDING_HEADERS = (
    "Machine label",
    "Finding",
    "Rule",
    "Family",
    "Severity",
    "Verdict",
    "Confidence (categorical level, not a probability)",
    "Values",
    "Observation",
    "Governing source",
    "Suggested action",
    "Evidence A",
    "Evidence B",
    "Review status",
    "Rounding",
    "Comparison",
    "Sources",
)
FINDING_WIDTHS = (34, 16, 12, 22, 11, 16, 16, 26, 60, 28, 50, 42, 42, 14, 40, 60, 80)
COVERAGE_HEADERS = ("Rule", "Eligible", "Checked", "Unassessed", "Reviewed", "Abstained")
RUN_HEADERS = ("Field", "Value")


def _head(sheet: Worksheet, context: ExportContext) -> None:
    sheet.append([MACHINE_LINE])
    sheet["A1"].font = Font(bold=True)
    sheet.append([f"Project {context.project_code} \u00b7 data mode {context.mode}"])
    sheet.append([NOT_AN_APPROVAL])
    sheet.append([])


def _header_row(sheet: Worksheet, headers: tuple[str, ...]) -> None:
    sheet.append(list(headers))
    for cell in sheet[sheet.max_row]:
        cell.font = Font(bold=True)
    sheet.freeze_panes = f"A{sheet.max_row + 1}"


def _append_evidence(sheet: Worksheet, values: list[str | int]) -> None:
    cells = [Cell(sheet, value=value) for value in values]
    for cell in cells:
        if isinstance(cell.value, str):
            cell.data_type = "s"
    sheet.append(cells)


def build_workbook_xlsx(context: ExportContext) -> bytes:
    workbook = Workbook()
    findings = workbook.active
    if findings is None:
        findings = workbook.create_sheet()
    findings.title = "Findings"
    _head(findings, context)
    _header_row(findings, FINDING_HEADERS)
    if not context.rows:
        findings.append([MACHINE_LINE, EMPTY_LINE])
    for row in context.rows:
        _append_evidence(
            findings,
            [
                MACHINE_LINE,
                row.finding_id,
                row.rule_id,
                row.family,
                row.severity,
                row.verdict,
                row.confidence_level,
                row.values,
                row.observation,
                row.governing_source,
                row.suggested_action,
                row.evidence_a,
                row.evidence_b,
                row.review_status,
                row.rounding,
                row.comparison,
                row.sources,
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
        _append_evidence(
            coverage,
            [
                line.rule_id,
                line.eligible,
                line.checked,
                line.unassessed,
                line.reviewed,
                "; ".join(line.abstained) if line.abstained else "none",
            ]
        )

    run = workbook.create_sheet("Run")
    _head(run, context)
    _header_row(run, RUN_HEADERS)
    for path, value in run_record_lines(context.run_record):
        _append_evidence(run, [path, value])
    run.column_dimensions["A"].width = 48
    run.column_dimensions["B"].width = 64

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
