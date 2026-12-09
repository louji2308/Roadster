"""Table cell → C1 claim building (L1B MUST: table→claims builder)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from contracts.models import Basis, EmptyState, PdfLocation, SheetLocation
from roadster.ledger.claims import (
    Table,
    TableCell,
    TableContext,
    cell_reference,
    claim_id,
    column_letters,
    rows_to_claims,
    table_to_claims,
    unmapped_headers,
)

CONTEXT = TableContext(doc_id="doc-syn-01", revision="R1", extractor="fixture", basis=Basis.DESIGN)

TABLE_3X5 = [
    ["Sl. No.", "Description", "Chainage", "Qty (cum)", "Rate"],
    ["1", "Granular sub-base", "Km 12+340", "1,250.50", "1,800"],
    ["2", "Wet mix macadam", "Km 12+500", "NIL", "2,100"],
    ["3", "Dense bituminous macadam", "Km 13+000", "not legible", "3,400"],
]


@pytest.fixture(scope="module")
def batch():
    return rows_to_claims(TABLE_3X5, CONTEXT)


def test_six_cells_per_row_become_claims(batch) -> None:
    assert batch.header_row == 0
    assert len(batch.claims) == 15  # 3 data rows, 5 mapped columns each
    assert batch.unmapped == ()


def test_values_are_decimal_not_float(batch) -> None:
    quantities = batch.by_attribute()["quantity"]
    assert [claim.value_decimal for claim in quantities] == [
        Decimal("1250.50"),
        None,
        None,
    ]
    assert all(
        isinstance(claim.value_decimal, Decimal)
        for claim in batch.claims
        if claim.value_decimal is not None
    )


def test_units_and_anchors_follow_the_header(batch) -> None:
    quantity = batch.by_attribute()["quantity"][0]
    assert quantity.unit == "cum"
    assert isinstance(quantity.anchor.location, PdfLocation)
    assert quantity.anchor.location.page == 1
    assert quantity.anchor.doc_id == "doc-syn-01"
    assert quantity.basis is Basis.DESIGN


def test_chainage_cell_carries_exact_metres(batch) -> None:
    chainages = batch.by_attribute()["chainage"]
    assert [claim.chainage_m for claim in chainages] == [
        Decimal("12340"),
        Decimal("12500"),
        Decimal("13000"),
    ]
    assert chainages[0].value_text == "Km 12+340"
    assert chainages[0].value_decimal is None


def test_nil_and_unreadable_cells_abstain(batch) -> None:
    quantities = batch.by_attribute()["quantity"]
    assert quantities[1].empty_state is EmptyState.NIL
    assert quantities[1].value_decimal is None
    assert quantities[2].empty_state is EmptyState.UNREADABLE
    assert quantities[2].literal == "not legible"
    assert quantities[2].value_text is None


def test_an_unreadable_cell_says_why_it_was_not_read(batch) -> None:
    quantities = batch.by_attribute()["quantity"]
    assert quantities[2].reason is not None
    assert "unreadable" in quantities[2].reason
    assert quantities[1].reason is None


def test_a_parse_failure_keeps_the_reason_code_and_detail() -> None:
    batch = rows_to_claims([["Chainage", "Qty (cum)"], ["Km 12+3x0", "5"]], CONTEXT)
    chainage = batch.by_attribute()["chainage"][0]
    assert chainage.empty_state is EmptyState.UNREADABLE
    assert chainage.reason is not None
    assert chainage.reason.startswith("MALFORMED")


def test_blank_cell_is_missing_not_zero() -> None:
    rows = [["Description", "Qty"], ["Earthwork", ""]]
    batch = rows_to_claims(rows, CONTEXT)
    claim = batch.by_attribute()["quantity"][0]
    assert claim.empty_state is EmptyState.MISSING
    assert claim.value_decimal is None


def test_ids_are_stable_and_unique(batch) -> None:
    ids = [claim.id for claim in batch.claims]
    assert len(set(ids)) == len(ids)
    again = rows_to_claims(TABLE_3X5, CONTEXT)
    assert [claim.id for claim in again.claims] == ids
    assert ids[0] == claim_id("doc-syn-01", "R1", 1, 0, 1, 0)


def test_entity_key_is_the_row_chainage_not_the_document(batch) -> None:
    keys = {claim.entity_key for claim in batch.claims}
    assert keys == {"Km 12+340", "Km 12+500", "Km 13+000"}


def test_unmapped_headers_are_reported_not_guessed() -> None:
    rows = [
        ["Description", "JV Partner Share", "Made up column"],
        ["Earthwork", "40%", "x"],
    ]
    batch = rows_to_claims(rows, CONTEXT)
    assert [item.observed_header for item in batch.unmapped] == [
        "JV Partner Share",
        "Made up column",
    ]
    assert {claim.attribute for claim in batch.claims} == {"description"}


def test_unmapped_occurrences_merge_across_tables() -> None:
    first = rows_to_claims([["Mystery", "Qty"], ["a", "1"]], CONTEXT)
    second = rows_to_claims([["Mystery", "Qty"], ["b", "2"]], CONTEXT)
    merged = unmapped_headers([first, second])
    assert [(item.observed_header, item.occurrences) for item in merged] == [("Mystery", 2)]


def test_empty_table_yields_empty_batch() -> None:
    batch = table_to_claims(Table(cells=()), CONTEXT)
    assert batch.claims == ()
    assert batch.unmapped == ()
    assert batch.header_row is None


def test_blank_rows_are_skipped_not_claimed() -> None:
    rows = [["Qty", "Rate"], ["1", "2"], ["", ""], ["3", "4"]]
    batch = rows_to_claims(rows, CONTEXT)
    assert batch.skipped_rows == (2,)
    assert {claim.entity_key.split("#r")[-1] for claim in batch.claims} == {"1", "3"}


def test_sheet_tables_anchor_to_a1_cells() -> None:
    table = Table.from_rows([["Qty"], ["12.5"]], sheet="BOQ", page=1)
    batch = table_to_claims(table, CONTEXT)
    location = batch.claims[0].anchor.location
    assert isinstance(location, SheetLocation)
    assert location.sheet == "BOQ"
    assert location.cell == "A2"


def test_missing_cells_in_a_short_row_are_missing_not_dropped() -> None:
    cells = (
        TableCell(row=0, column=0, text="Qty"),
        TableCell(row=0, column=1, text="Rate"),
        TableCell(row=1, column=0, text="10"),
    )
    batch = table_to_claims(Table(cells=cells), CONTEXT)
    rate = batch.by_attribute()["rate"][0]
    assert rate.empty_state is EmptyState.MISSING
    assert rate.literal == ""


@pytest.mark.parametrize(
    ("column", "letters"),
    [(0, "A"), (25, "Z"), (26, "AA"), (27, "AB"), (51, "AZ"), (52, "BA")],
)
def test_column_letters(column: int, letters: str) -> None:
    assert column_letters(column) == letters


def test_cell_reference_is_one_based() -> None:
    assert cell_reference(0, 0) == "A1"
    assert cell_reference(9, 2) == "C10"
