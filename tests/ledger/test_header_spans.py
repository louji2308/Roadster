"""P10-04: merged header cells and two-row headers. Tables are built in code."""

from __future__ import annotations

from roadster.extract.pdf import Cell
from roadster.ledger.claims import TableContext, rows_to_claims
from roadster.pipeline.extract import expand_header_spans

CONTEXT = TableContext(doc_id="doc", revision="r1", extractor="test")


def _cell(row: int, column: int, text: str, row_span: int = 1, column_span: int = 1) -> Cell:
    return Cell(
        row=row,
        column=column,
        text=text,
        bbox=(0.0, 0.0, 1.0, 1.0),
        row_span=row_span,
        column_span=column_span,
    )


def test_a_merged_header_names_every_column_it_covers() -> None:
    cells = [
        _cell(0, 0, "Structure"),
        _cell(0, 1, "Chainage", column_span=2),
        _cell(1, 0, ""),
        _cell(1, 1, "Km"),
        _cell(1, 2, "Ref"),
    ]
    expanded = {(c.row, c.column): c.text for c in expand_header_spans(cells)}
    assert expanded[(0, 1)] == "Chainage"
    assert expanded[(0, 2)] == "Chainage"


def test_a_merged_data_cell_is_not_copied_across_rows() -> None:
    cells = [
        _cell(0, 0, "Structure"),
        _cell(0, 1, "Span"),
        _cell(1, 0, "BR-01"),
        _cell(1, 1, "30", column_span=2),
    ]
    expanded = {(c.row, c.column): c.text for c in expand_header_spans(cells)}
    assert (1, 2) not in expanded


def test_a_two_row_header_combines_its_rows_per_column() -> None:
    batch = rows_to_claims(
        [
            ["Chainage", "Span"],
            ["(km)", "(m)"],
            ["12+480", "30"],
            ["13+000", "25"],
        ],
        CONTEXT,
    )
    attributes = {claim.attribute for claim in batch.claims}
    assert "chainage" in attributes
    assert any(claim.attribute == "span_m" for claim in batch.claims)


def test_a_text_only_second_row_is_data_not_header() -> None:
    batch = rows_to_claims(
        [
            ["Chainage", "Remarks"],
            ["Old bridge", "to be replaced"],
            ["12+480", "30"],
        ],
        CONTEXT,
    )
    assert any(claim.attribute == "chainage" for claim in batch.claims)
