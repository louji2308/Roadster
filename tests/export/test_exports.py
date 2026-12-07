"""Officer exports: the PDF and XLSX carry the findings, the evidence and the review line, and nothing else."""

from __future__ import annotations

import io

import pdfplumber
from openpyxl import load_workbook
from roadster.api import mock
from roadster.export import build_context, build_letter_pdf, build_workbook_xlsx
from roadster.export.model import EMPTY_LINE, MACHINE_LINE


def _context(findings=None, mode: str = "SYNTHETIC"):  # type: ignore[no-untyped-def]
    return build_context(
        "SYN-DPR-001",
        mode,
        mock.FINDINGS if findings is None else findings,
        lambda finding_id: "CONFIRMED" if finding_id == "SYN-F-002" else "OPEN",
        mock.COVERAGE,
    )


def _pdf_text(content: bytes) -> str:
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def test_letter_lists_every_finding_with_its_evidence_and_status() -> None:
    text = _pdf_text(build_letter_pdf(_context()))
    assert MACHINE_LINE in text
    for finding in mock.FINDINGS:
        assert finding.id in text
    assert "550.00 mm" in text
    assert "SYN-DOC-SCHEDULE-B rev R1, page 14" in text
    assert "CONFIRMED" in text
    assert "Prototype; confers no right or preference" in text


def test_letter_says_when_a_run_raised_nothing() -> None:
    text = _pdf_text(build_letter_pdf(_context(findings=[])))
    assert EMPTY_LINE in text
    assert "SYN-F-001" not in text


def test_letter_marks_synthetic_data() -> None:
    assert "SYNTHETIC" in _pdf_text(build_letter_pdf(_context(mode="SYNTHETIC")))
    assert "SYNTHETIC" not in _pdf_text(build_letter_pdf(_context(mode="REAL")))


def test_workbook_has_one_row_per_finding_with_key_cells() -> None:
    book = load_workbook(io.BytesIO(build_workbook_xlsx(_context())))
    sheet = book["Findings"]
    assert sheet["A1"].value == MACHINE_LINE
    header_row = next(row for row in range(1, sheet.max_row + 1) if sheet.cell(row, 1).value == "Finding")
    assert sheet.cell(header_row, 13).value == "Review status"
    rows = {
        sheet.cell(row, 1).value: row
        for row in range(header_row + 1, sheet.max_row + 1)
        if sheet.cell(row, 1).value
    }
    assert set(rows) == {finding.id for finding in mock.FINDINGS}
    first = rows["SYN-F-001"]
    assert sheet.cell(first, 4).value == "CRITICAL"
    assert sheet.cell(first, 5).value == "CONFLICT"
    assert sheet.cell(first, 11).value == "SYN-DOC-SCHEDULE-B rev R1, page 14"
    assert sheet.cell(first, 12).value == "SYN-DOC-REPORT rev R0, page 9"
    assert sheet.cell(first, 13).value == "OPEN"
    assert sheet.cell(rows["SYN-F-002"], 13).value == "CONFIRMED"


def test_workbook_coverage_sheet_matches_the_run() -> None:
    sheet = load_workbook(io.BytesIO(build_workbook_xlsx(_context())))["Coverage"]
    assert sheet["A1"].value == MACHINE_LINE
    rules = [sheet.cell(row, 1).value for row in range(1, sheet.max_row + 1)]
    for record in mock.COVERAGE:
        assert record.rule_id in rules


def test_workbook_with_no_findings_says_so() -> None:
    sheet = load_workbook(io.BytesIO(build_workbook_xlsx(_context(findings=[]))))["Findings"]
    values = [sheet.cell(row, 1).value for row in range(1, sheet.max_row + 1)]
    assert EMPTY_LINE in values
    assert "SYN-F-001" not in values
