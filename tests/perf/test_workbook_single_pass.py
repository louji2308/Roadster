"""The workbook read gives the values a cell-by-cell read gives, from one pass over each sheet."""

from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from roadster.extract.workbook import WorkbookCell, _merge_ranges, extract_workbook


def _with_cached_results(data: bytes) -> bytes:
    counter = iter(range(1, 10**6))
    return re.sub(
        rb"</f><v\s*/>|</f><v></v>|</f>(?!<v>)",
        lambda _match: b"</f><v>" + str(next(counter)).encode() + b"</v>",
        data,
    )


def _build(path: Path, rows: int) -> None:
    book = Workbook()
    sheet = book.active
    sheet.title = "Schedule"
    sheet["A1"] = "Item"
    sheet["C1"] = "Quantities"
    sheet.merge_cells("A1:B2")
    sheet.merge_cells("C1:E1")
    sheet.merge_cells("A3:A4")
    sheet["A3"] = "data"
    sheet["C2"] = "Qty"
    for index in range(5, rows + 5):
        sheet.append(
            [f"{index}", f"Desc {index}", None, index * 3, 120 + index % 7, f"=D{index}*E{index}"]
        )
    other = book.create_sheet("Second")
    other["B2"] = "Head"
    other.merge_cells("B2:D2")
    other["C3"] = "x"
    other["A9"] = "=Second!B2"
    book.create_sheet("Empty")
    book.save(path)
    # openpyxl writes no cached results; give every formula one so the cached read has values.
    temporary = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(temporary, "w") as sink:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename.startswith("xl/worksheets/sheet"):
                data = _with_cached_results(data)
            sink.writestr(item, data)
    shutil.move(temporary, path)


def _cell_by_cell(path: Path) -> list[WorkbookCell]:
    """The read this module used to make: one random-access lookup per formula."""
    formulas = load_workbook(path, data_only=False, read_only=True, keep_links=False)
    cached = load_workbook(path, data_only=True, read_only=True, keep_links=False)
    found = []
    try:
        for sheet in formulas:
            lookup = cached[sheet.title]
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.value is None or cell.data_type != "f":
                        continue
                    found.append(
                        WorkbookCell(
                            sheet=sheet.title,
                            cell=cell.coordinate,
                            value=None,
                            formula=cell.value,
                            cached_value=lookup[cell.coordinate].value,
                            is_error=False,
                        )
                    )
    finally:
        formulas.close()
        cached.close()
    return found


def test_cached_values_match_cell_by_cell_lookup(tmp_path: Path) -> None:
    path = tmp_path / "book.xlsx"
    _build(path, 60)
    read = [cell for cell in extract_workbook(path) if cell.formula is not None]
    expected = _cell_by_cell(path)
    assert expected and all(cell.cached_value is not None for cell in expected)
    by_cell = {(cell.sheet, cell.cell): cell for cell in read}
    for cell in expected:
        got = by_cell[(cell.sheet, cell.cell)]
        assert (got.formula, got.cached_value) == (cell.formula, cell.cached_value)
    assert len(read) == len(expected)


def test_merged_ranges_match_a_full_load(tmp_path: Path) -> None:
    path = tmp_path / "book.xlsx"
    _build(path, 20)
    full = load_workbook(path, data_only=False)
    try:
        expected = {
            sheet.title: {
                (r.min_row, r.min_col, r.max_row, r.max_col) for r in sheet.merged_cells.ranges
            }
            for sheet in full.worksheets
        }
    finally:
        full.close()
    streamed = _merge_ranges(path, [sheet for sheet in expected])
    assert {title: set(items) for title, items in streamed.items()} == expected
    assert expected["Schedule"] and expected["Second"] and not expected["Empty"]


def test_merged_header_covers_the_cells_it_spans(tmp_path: Path) -> None:
    path = tmp_path / "book.xlsx"
    _build(path, 10)
    cells = {(cell.sheet, cell.cell): cell for cell in extract_workbook(path)}
    assert cells[("Schedule", "B1")].value == "Item"
    assert cells[("Schedule", "D1")].value == "Quantities"
    assert cells[("Schedule", "E1")].value == "Quantities"
    assert cells[("Second", "D2")].value == "Head"
