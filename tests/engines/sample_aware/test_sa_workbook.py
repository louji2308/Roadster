"""Workbook integrity (D17) on seed-0 and on hard negatives."""

from __future__ import annotations

from collections import Counter

from contracts.models import Mode
from roadster.engines.workbook import engine
from roadster.engines.workbook.claims import claims_from_workbook
from roadster.extract.workbook import WorkbookCell
from support import Ctx, entity_keys, load_seed0_claims


def _cell(
    sheet: str, cell: str, value: object = None, formula: str | None = None, error: bool = False
) -> WorkbookCell:
    return WorkbookCell(
        sheet=sheet, cell=cell, value=value, formula=formula, cached_value=None, is_error=error
    )


def _run(cells: list[WorkbookCell]):
    claims = claims_from_workbook("BOQ", "R3", cells)
    return engine.run(Ctx(claims)), claims


def test_seed0_reports_error_cells_and_subtotal_mismatch():
    claims = load_seed0_claims()
    candidates = [c for c in engine.run(Ctx(claims)) if c.family == "D17"]
    reasons = Counter(c.reason_code for c in candidates)
    assert reasons == {"ERROR_CELL": 2, "SUBTOTAL_MISMATCH": 1}
    keys = entity_keys(claims)
    flagged = sorted(keys[c.claim_ids[0]] for c in candidates)
    assert flagged == ["Items!H10", "Items!I10", "Items!I8"]
    assert all(c.mode is Mode.SYNTHETIC for c in candidates)


def test_consistent_subtotal_is_silent():
    cells = [
        _cell("Items", "A1", "Sl."),
        _cell("Items", "B1", "Item code"),
        _cell("Items", "C1", "Amount (Rs.)"),
        _cell("Items", "B2", "EW-01"),
        _cell("Items", "C2", 100),
        _cell("Items", "B3", "GSB-01"),
        _cell("Items", "C3", 200),
        _cell("Items", "B4", "SUB-TOTAL"),
        _cell("Items", "C4", 300),
        _cell("Items", "B5", "CARRIED-FWD"),
        _cell("Items", "C5", 300),
    ]
    candidates, _ = _run(cells)
    assert candidates == []


def test_subtotal_is_abstained_when_a_component_is_an_error():
    cells = [
        _cell("Items", "B1", "Item code"),
        _cell("Items", "C1", "Amount (Rs.)"),
        _cell("Items", "B2", "EW-01"),
        _cell("Items", "C2", "#REF!", error=True),
        _cell("Items", "B3", "SUB-TOTAL"),
        _cell("Items", "C3", 999),
    ]
    candidates, _ = _run(cells)
    assert [c.reason_code for c in candidates] == ["ERROR_CELL"]


def test_constant_inside_formula_column_is_flagged():
    cells = [
        _cell("Items", "A1", "Quantity"),
        _cell("Items", "B1", "Amount (Rs.)"),
        _cell("Items", "A2", 2),
        _cell("Items", "B2", None, formula="=A2*10"),
        _cell("Items", "A3", 3),
        _cell("Items", "B3", None, formula="=A3*10"),
        _cell("Items", "A4", 4),
        _cell("Items", "B4", None, formula="=A4*10"),
        _cell("Items", "A5", 5),
        _cell("Items", "B5", 999),
    ]
    candidates, claims = _run(cells)
    keys = entity_keys(claims)
    assert [(c.reason_code, keys[c.claim_ids[0]]) for c in candidates] == [
        ("HARDCODED_IN_FORMULA_COLUMN", "Items!B5")
    ]


def test_all_constant_column_is_silent():
    cells = [
        _cell("Items", "B1", "Amount (Rs.)"),
        _cell("Items", "B2", 10),
        _cell("Items", "B3", 20),
        _cell("Items", "B4", 30),
    ]
    candidates, _ = _run(cells)
    assert candidates == []


def test_error_cells_are_reported_without_an_amount_column():
    cells = [_cell("Notes", "A1", "Remark"), _cell("Notes", "A2", "#REF!", error=True)]
    candidates, _ = _run(cells)
    assert [c.reason_code for c in candidates] == ["ERROR_CELL"]
