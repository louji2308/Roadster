from __future__ import annotations

from pathlib import Path

from contracts.models import DocType, EmptyState
from roadster.coverage import build_coverage
from roadster.extract.workbook import WorkbookCell
from roadster.ledger.claims import TableCell
from roadster.pipeline.extract import (
    PackageDocument,
    ReadUnit,
    _column_index,
    _cost_claims,
    _is_schedule_like,
    _mark_inconclusive,
    _sheet_tables,
    _unit_records,
)


def _cell(sheet: str, cell: str, value: object, formula: str | None = None) -> WorkbookCell:
    return WorkbookCell(
        sheet=sheet,
        cell=cell,
        value=None if formula else value,
        formula=formula,
        cached_value=value if formula else None,
        is_error=False,
    )


def test_column_index_follows_spreadsheet_letters() -> None:
    assert _column_index("A") == 0
    assert _column_index("Z") == 25
    assert _column_index("AA") == 26


def test_sheet_tables_group_cells_by_sheet_and_use_cached_formula_values() -> None:
    cells = [
        _cell("Costs", "A1", "Chainage"),
        _cell("Costs", "B1", "Amount"),
        _cell("Costs", "A2", 100),
        _cell("Costs", "B2", 0, formula="=A2*0"),
        _cell("Costs", "C2", None),
        _cell("Curve", "A1", "Radius"),
    ]
    tables = _sheet_tables(cells)
    assert [table.sheet for table in tables] == ["Costs", "Curve"]
    costs = {(c.row, c.column): c.text for c in tables[0].cells}
    assert costs == {(0, 0): "Chainage", (0, 1): "Amount", (1, 0): "100", (1, 1): "0"}
    assert tables[1].cells[0].text == "Radius"


def _rows(*rows: list[str]) -> list[TableCell]:
    return [
        TableCell(row=row, column=column, text=text)
        for row, values in enumerate(rows)
        for column, text in enumerate(values)
    ]


def test_schedule_like_table_is_recognised_by_a_chainage_or_count_header() -> None:
    assert _is_schedule_like(_rows(["Ch. (km)", "Remarks"], ["5+200", "Culvert"]))
    assert _is_schedule_like(_rows(["Sl. No.", "Item"], ["1", "Culvert"]))
    assert not _is_schedule_like(_rows(["Description", "Remarks"], ["BR-02 bridge", "Ok"]))
    assert not _is_schedule_like([])


def _document(doc_type: DocType = DocType.REPORT) -> PackageDocument:
    return PackageDocument(
        id="doc-1",
        type=doc_type,
        revision="1",
        path=Path("report.pdf"),
        relative="report.pdf",
        format="pdf",
        sha256="0" * 64,
        status="OK",
    )


def test_repeated_cost_label_keeps_both_amounts_as_unreadable() -> None:
    box = (0.0, 0.0, 1.0, 1.0)
    cells = [
        TableCell(row=0, column=0, text="Estimated cost (Rs.)", bbox=box),
        TableCell(row=0, column=1, text="100000", bbox=box),
        TableCell(row=1, column=0, text="Estimated cost (Rs.)", bbox=box),
        TableCell(row=1, column=1, text="200000", bbox=box),
    ]
    claims = _cost_claims(_document(), 1, 0, cells)
    assert [claim.empty_state for claim in claims] == [EmptyState.UNREADABLE] * 2
    assert all(claim.value_decimal is None and claim.value_text is None for claim in claims)
    assert [claim.literal for claim in claims] == ["100000", "200000"]


def test_unmatched_schedule_page_is_inconclusive_in_coverage() -> None:
    document = _document()
    units = [
        ReadUnit(kind="page", ref=3, read=True, reason=None),
        ReadUnit(kind="page", ref=4, read=True, reason=None),
    ]
    marked = _mark_inconclusive(units, {3})
    coverage = build_coverage({"records": _unit_records(document, marked, [])})
    lines = {unit["ref"]: unit for unit in coverage["documents"][0]["units"]}
    assert lines[3]["status"] == "abstained"
    assert lines[3]["reason"].startswith("INCONCLUSIVE")
    assert lines[4]["status"] == "read"
    assert lines[4]["reason"] is None
