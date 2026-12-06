from __future__ import annotations

from roadster.extract.workbook import WorkbookCell
from roadster.pipeline.extract import _column_index, _sheet_tables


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
