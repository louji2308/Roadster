from decimal import Decimal

from contracts.models import EmptyState
from roadster.engines.kmz.claims import STRUCTURE, claims_from_structure_table
from roadster.extract.pdf import Cell, Table

BOX = (10.0, 20.0, 110.0, 30.0)


def _cell(row: int, column: int, text: str, bbox: tuple[float, float, float, float] = BOX) -> Cell:
    return Cell(row=row, column=column, text=text, bbox=bbox, row_span=1, column_span=1)


def _table(*rows: list[str | None]) -> Table:
    cells = [
        _cell(row_index, column, text)
        for row_index, row in enumerate(rows)
        for column, text in enumerate(row)
        if text is not None
    ]
    return Table(cells=tuple(cells))


def _claims(table: Table):
    return claims_from_structure_table("doc-1", "1", 4, table)


def test_blank_chainage_beside_structure_code_is_unreadable_not_guessed():
    claims = _claims(_table(["Description", "Chainage (km)"], ["BR-01 Minor bridge", "   "]))

    assert [claim.entity_key for claim in claims] == ["BR-01"]
    assert claims[0].entity_type == STRUCTURE
    assert claims[0].empty_state is EmptyState.UNREADABLE
    assert claims[0].value_decimal is None
    assert claims[0].chainage_m is None


def test_structure_row_without_chainage_cell_is_kept_as_unreadable_at_the_row():
    description_box = (10.0, 50.0, 110.0, 60.0)
    table = Table(
        cells=(
            _cell(0, 0, "Description"),
            _cell(0, 1, "Chainage (km)"),
            _cell(1, 0, "BR-02 Minor bridge", bbox=description_box),
        )
    )

    claims = _claims(table)

    assert [claim.entity_key for claim in claims] == ["BR-02"]
    assert claims[0].empty_state is EmptyState.UNREADABLE
    assert claims[0].anchor.location.page == 4
    assert claims[0].anchor.location.bbox == description_box


def test_readable_chainage_still_gives_exact_metres():
    claims = _claims(_table(["Description", "Chainage (km)"], ["BR-03 Minor bridge", "5+200"]))

    assert len(claims) == 1
    assert claims[0].empty_state is None
    assert claims[0].chainage_m == Decimal("5200")
    assert claims[0].unit == "m"


def test_row_without_a_structure_code_is_not_a_structure_claim():
    claims = _claims(
        _table(
            ["Description", "Chainage (km)"],
            ["Total", None],
            ["Subtotal of bridges", "5+200"],
        )
    )

    assert claims == []
