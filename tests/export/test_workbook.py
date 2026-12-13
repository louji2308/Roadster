from __future__ import annotations

import io
from typing import Any

from openpyxl import load_workbook
from roadster.export import build_context, build_workbook_xlsx
from roadster.export.model import EMPTY_LINE, MACHINE_LINE, NO_RUN_RECORD

from tests.export.builders import findings

HEADER_ROW = 5
RUN_RECORD: dict[str, Any] = {
    "mode": "REAL",
    "versions": {"skeptic": "skeptic-1", "ledger": "ledger-1"},
    "registry": {"severity_policy_version": 2, "provisions": 3, "rule_cards": None},
    "inputs": [{"doc_id": "SYN-DOC-A", "sha256": "ab" * 32}],
}


def _sheet_rows(data: bytes, name: str) -> list[tuple[Any, ...]]:
    workbook = load_workbook(io.BytesIO(data))
    return list(workbook[name].iter_rows(values_only=True))


def test_findings_sheet_reads_back_one_row_with_machine_label() -> None:
    items = findings()
    context = build_context("SYN-PRJ-1", "REAL", items, lambda _id: "NOT_REVIEWED", [])
    rows = _sheet_rows(build_workbook_xlsx(context), "Findings")
    assert rows[HEADER_ROW - 1][0] == "Machine label"
    first = rows[HEADER_ROW]
    assert first[0] == MACHINE_LINE
    assert first[1] == items[0].id
    assert first[2] == "SYN-RULE-X"
    assert first[4] == items[0].severity.value
    assert first[5] == "CONFLICT"
    assert first[7] == "10.00 m / 12.00 m"
    assert first[8] == items[0].observation_text
    assert first[13] == "NOT_REVIEWED"
    assert rows[HEADER_ROW - 1][14] == "Rounding"
    assert first[14] == "not determined"


def test_every_finding_row_carries_the_machine_label() -> None:
    items = findings()
    context = build_context("SYN-PRJ-1", "REAL", items, lambda _id: "NOT_REVIEWED", [])
    rows = _sheet_rows(build_workbook_xlsx(context), "Findings")[HEADER_ROW:]
    assert len(rows) == len(items)
    assert all(row[0] == MACHINE_LINE for row in rows)


def test_empty_run_has_a_labelled_empty_row() -> None:
    context = build_context("SYN-PRJ-1", "REAL", [], lambda _id: "NOT_REVIEWED", [])
    rows = _sheet_rows(build_workbook_xlsx(context), "Findings")[HEADER_ROW:]
    assert rows[0][:2] == (MACHINE_LINE, EMPTY_LINE)
    assert len(rows) == 1


def test_run_sheet_lists_the_run_record_fields() -> None:
    context = build_context("SYN-PRJ-1", "REAL", [], lambda _id: "NOT_REVIEWED", [], RUN_RECORD)
    rows = _sheet_rows(build_workbook_xlsx(context), "Run")
    assert rows[HEADER_ROW - 1][:2] == ("Field", "Value")
    lines = {row[0]: row[1] for row in rows[HEADER_ROW:]}
    assert lines["mode"] == "REAL"
    assert lines["versions.skeptic"] == "skeptic-1"
    assert lines["registry.provisions"] == "3"
    assert lines["registry.rule_cards"] == "not recorded"
    assert lines["inputs[0].doc_id"] == "SYN-DOC-A"


def test_run_sheet_says_when_no_run_record_was_supplied() -> None:
    context = build_context("SYN-PRJ-1", "REAL", [], lambda _id: "NOT_REVIEWED", [])
    rows = _sheet_rows(build_workbook_xlsx(context), "Run")
    assert rows[-1] == ("run record", NO_RUN_RECORD)


def test_workbook_has_findings_coverage_and_run_sheets() -> None:
    context = build_context("SYN-PRJ-1", "REAL", findings(), lambda _id: "NOT_REVIEWED", [])
    workbook = load_workbook(io.BytesIO(build_workbook_xlsx(context)))
    assert workbook.sheetnames == ["Findings", "Coverage", "Run"]
    for name in workbook.sheetnames:
        assert workbook[name]["A1"].value == MACHINE_LINE


def test_coverage_sheet_lists_abstentions_per_rule() -> None:
    from contracts.models import CoverageRecord

    record = CoverageRecord(
        rule_id="SYN-RULE-COVER",
        eligible=2,
        checked=1,
        unassessed=1,
        reviewed=0,
        abstained=["no bid date"],
    )
    context = build_context("SYN-PRJ-1", "REAL", [], lambda _id: "NOT_REVIEWED", [record])
    rows = _sheet_rows(build_workbook_xlsx(context), "Coverage")
    header = next(row for row in rows if row and row[0] == "Rule")
    assert header[-1] == "Abstained"
    assert any("no bid date" in str(cell) for row in rows for cell in row if cell)
