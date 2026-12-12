"""P3-10: workbook error cells and cached values that disagree with their own sum."""

from decimal import Decimal

from contracts.models import Claim, SheetLocation
from roadster.engines.workbook.engine import WorkbookIntegrityEngine

from tests.known_answers.builders import claim, ctx


def _cell(cid: str, sheet: str, cell: str, attribute: str, **kwargs) -> Claim:
    return claim(
        cid,
        attribute,
        entity=f"{sheet}!{cell}",
        entity_type="workbook_cell",
        location=SheetLocation(sheet=sheet, cell=cell),
        **kwargs,
    )


def _run(*claims: Claim):
    return WorkbookIntegrityEngine().run(ctx(*claims))


def test_error_cell_is_reported_with_its_sheet_and_cell() -> None:
    candidates = _run(_cell("E1", "COST", "F9", "error", text="#REF!"))

    assert [item.reason_code for item in candidates] == ["ERROR_CELL"]
    assert candidates[0].claim_ids == ["E1"]


def test_cached_value_that_disagrees_with_its_sum_is_reported() -> None:
    claims = [
        _cell("A1", "COST", "D2", "value", number="100"),
        _cell("A2", "COST", "D3", "value", number="200"),
        _cell("F1", "COST", "D4", "formula", text="=SUM(D2:D3)"),
        _cell("C1", "COST", "D4", "cached", number="250"),
    ]

    candidates = _run(*claims)

    assert [item.reason_code for item in candidates] == ["CACHED_VALUE_MISMATCH"]
    assert candidates[0].claim_ids == ["F1"]


def test_cached_value_that_agrees_with_its_sum_is_silent() -> None:
    claims = [
        _cell("A1", "COST", "D2", "value", number="100"),
        _cell("A2", "COST", "D3", "value", number="200"),
        _cell("F1", "COST", "D4", "formula", text="=SUM(D2:D3)"),
        _cell("C1", "COST", "D4", "cached", number="300"),
    ]

    assert _run(*claims) == []


def test_a_formula_this_engine_cannot_recompute_is_left_alone() -> None:
    claims = [
        _cell("A1", "COST", "D2", "value", number="100"),
        _cell("F1", "COST", "D4", "formula", text="=IF(A1>0,D2*1.18,0)"),
        _cell("C1", "COST", "D4", "cached", number="999"),
    ]

    assert _run(*claims) == []


def test_a_missing_range_member_means_no_recompute() -> None:
    claims = [
        _cell("A1", "COST", "D2", "value", number="100"),
        _cell("F1", "COST", "D4", "formula", text="=SUM(D2:D3)"),
        _cell("C1", "COST", "D4", "cached", number="250"),
    ]

    assert _run(*claims) == []


def test_the_comparison_uses_decimal_with_a_half_paisa_tolerance() -> None:
    claims = [
        _cell("A1", "COST", "D2", "value", number="0.1"),
        _cell("A2", "COST", "D3", "value", number="0.2"),
        _cell("F1", "COST", "D4", "formula", text="=SUM(D2:D3)"),
        _cell("C1", "COST", "D4", "cached", number="0.3"),
    ]

    assert _run(*claims) == []
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
