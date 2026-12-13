from __future__ import annotations

import io
from typing import Any

from openpyxl import load_workbook
from roadster.export import build_context, build_letter_pdf, build_workbook_xlsx
from roadster.export.model import (
    COMPARISON_UNAVAILABLE,
    EMPTY_LINE,
    MACHINE_LINE,
    NO_CALCULATION,
    NO_RUN_RECORD,
)

from tests.export.builders import calculated, findings
from tests.export.test_letter import _text
from tests.skeptic.factories import claim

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


def test_source_strings_are_written_as_literal_text() -> None:
    finding = findings()[0]
    first = finding.values[0].model_copy(update={"literal": "=1+1", "unit": None})
    finding = finding.model_copy(update={"values": [first, *finding.values[1:]], "governing_source": "#N/A"})
    context = build_context("SYN-PRJ-1", "REAL", [finding], lambda _: "OPEN", [], run_record={"note": "=1+2"})
    workbook = load_workbook(io.BytesIO(build_workbook_xlsx(context)))
    assert workbook["Findings"]["H6"].value.startswith("=1+1")
    assert workbook["Findings"]["H6"].data_type == "s"
    assert workbook["Findings"]["J6"].value == "#N/A"
    assert workbook["Findings"]["J6"].data_type == "s"
    assert workbook["Run"]["B6"].value == "=1+2"
    assert workbook["Run"]["B6"].data_type == "s"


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


COMPARISON_COLUMN = 15
SOURCES_COLUMN = 16


def test_findings_sheet_reads_back_the_comparison_and_every_operand_source() -> None:
    items, claims = calculated()
    status = {items[0].id: "OPEN", items[1].id: "FOLLOW_UP"}
    context = build_context("SYN-PRJ-1", "REAL", items, lambda item: status[item], [], claims=claims)
    rows = _sheet_rows(build_workbook_xlsx(context), "Findings")
    assert rows[HEADER_ROW - 1][COMPARISON_COLUMN] == "Comparison"
    assert rows[HEADER_ROW - 1][SOURCES_COLUMN] == "Sources"

    length, line = rows[HEADER_ROW:]
    assert length[1] == items[0].id and line[1] == items[1].id
    assert (length[13], line[13]) == ("OPEN", "FOLLOW_UP")
    assert length[0] == MACHINE_LINE and line[0] == MACHINE_LINE
    assert length[COMPARISON_COLUMN] == (
        "Calculation: stated length 4.999 km; computed length 5.000 km = "
        "(end chainage 5000 m - start chainage 0 m) / 1000, rounded half up to three decimal places."
    )
    assert line[COMPARISON_COLUMN] == (
        "Calculation: stated amount 12; calculated amount 10.00 = quantity 2 x rate 5, "
        "rounded half up to two decimal places."
    )
    assert length[SOURCES_COLUMN] == (
        "stated length: 4.999 km (SYN-DOC-A rev SYN-REV-1, page 1); "
        "end chainage: 5000 m (SYN-DOC-A rev SYN-REV-1, page 3); "
        "start chainage: 0 m (SYN-DOC-A rev SYN-REV-1, page 2)"
    )
    assert line[SOURCES_COLUMN] == (
        "stated amount: 12 (SYN-DOC-BOQ rev SYN-REV-1, page 4); "
        "quantity: 2 (SYN-DOC-BOQ rev SYN-REV-1, page 5); "
        "rate: 5 (SYN-DOC-BOQ rev SYN-REV-1, page 6)"
    )
    # The finding's own wording ends with the same comparison.
    assert str(length[COMPARISON_COLUMN]) in items[0].observation_text
    assert str(line[COMPARISON_COLUMN]) in items[1].observation_text


def test_pdf_and_workbook_show_the_same_comparison_and_sources() -> None:
    items, claims = calculated()
    context = build_context("SYN-PRJ-1", "REAL", items, lambda _id: "OPEN", [], claims=claims)
    rows = _sheet_rows(build_workbook_xlsx(context), "Findings")[HEADER_ROW:]
    pdf = _text(build_letter_pdf(context))
    for row in rows:
        assert row[COMPARISON_COLUMN] in pdf
        assert row[SOURCES_COLUMN] in pdf


def test_workbook_states_a_direct_comparison_and_missing_claims() -> None:
    items = findings()
    direct = build_context("SYN-PRJ-1", "REAL", items, lambda _id: "NOT_REVIEWED", [], claims=[])
    # An empty claim list is a view without the cited claims: nothing can be rebuilt.
    rows = _sheet_rows(build_workbook_xlsx(direct), "Findings")[HEADER_ROW:]
    assert {row[COMPARISON_COLUMN] for row in rows} == {COMPARISON_UNAVAILABLE}
    assert all("SYN-DOC-A rev SYN-REV-1, page 1" in str(row[SOURCES_COLUMN]) for row in rows)

    cited = [claim(cid, "1.00") for cid in ("a", "b", "c", "d")]
    context = build_context("SYN-PRJ-1", "REAL", items, lambda _id: "NOT_REVIEWED", [], claims=cited)
    rows = _sheet_rows(build_workbook_xlsx(context), "Findings")[HEADER_ROW:]
    assert {row[COMPARISON_COLUMN] for row in rows} == {NO_CALCULATION}


def test_a_document_id_in_the_wording_and_evidence_reads_as_its_file_name() -> None:
    from roadster.export.model import build_context

    context = build_context(
        "SYN-PROJECT",
        "REAL",
        findings(),
        lambda _finding_id: "OPEN",
        [],
        document_names={"SYN-DOC-A": "report.pdf", "SYN-DOC-B": "schedule.pdf"},
    )
    text = " ".join(f"{row.observation} {row.evidence_a} {row.evidence_b}" for row in context.rows)
    assert "SYN-DOC-A" not in text and "SYN-DOC-B" not in text
    assert "report.pdf" in text and "schedule.pdf" in text
