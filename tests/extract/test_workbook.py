from openpyxl import Workbook

from roadster.extract.workbook import extract_workbook


def test_workbook_preserves_formula_and_cell_addresses(tmp_path):
    path = tmp_path / "synthetic.xlsx"
    book = Workbook()
    book.active.title = "Synthetic"
    book.active["A1"] = 4
    book.active["A2"] = "=A1*2"
    book.active["A3"] = "#DIV/0!"
    book.save(path)

    result = extract_workbook(path)
    cells = {cell.cell: cell for cell in result}

    assert cells["A1"].value == 4
    assert cells["A2"].formula == "=A1*2"
    assert cells["A2"].cached_value is None
    assert cells["A3"].is_error
    assert all(cell.sheet == "Synthetic" for cell in result)
