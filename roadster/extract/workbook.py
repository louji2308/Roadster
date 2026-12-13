"""Read workbook cells without evaluating formulas or running macros."""

import csv
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


@dataclass(frozen=True, slots=True)
class WorkbookCell:
    sheet: str
    cell: str
    value: Any
    formula: str | None
    cached_value: Any
    is_error: bool


def extract_workbook(path: Path) -> tuple[WorkbookCell, ...]:
    formulas = load_workbook(path, data_only=False, read_only=True, keep_links=False)
    cached = load_workbook(path, data_only=True, read_only=True, keep_links=False)
    try:
        results = []
        titles = []
        for sheet in formulas:
            titles.append(sheet.title)
            sheet_cells = []
            wanted: set[str] = set()
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.value is None:
                        continue
                    sheet_cells.append(cell)
                    if cell.data_type == "f":
                        wanted.add(cell.coordinate)
            cache = _cached_values(cached[sheet.title], wanted) if wanted else {}
            for cell in sheet_cells:
                formula = cell.value if cell.data_type == "f" else None
                results.append(
                    WorkbookCell(
                        sheet=sheet.title,
                        cell=cell.coordinate,
                        value=None if formula else cell.value,
                        formula=formula,
                        cached_value=cache.get(cell.coordinate) if formula else None,
                        is_error=cell.data_type == "e",
                    )
                )
        results.extend(_merged_header_fills(path, results, titles))
        return tuple(results)
    finally:
        formulas.close()
        cached.close()


def _cached_values(sheet: Any, wanted: set[str]) -> dict[str, Any]:
    """The cached value of each wanted coordinate, in one pass over the sheet.

    A read-only sheet answers `sheet[coordinate]` by scanning rows from the top, so asking cell by cell
    is quadratic in the number of formulas. One pass gives the same values.
    """
    found: dict[str, Any] = {}
    remaining = len(wanted)
    for row in sheet.iter_rows():
        for cell in row:
            value = cell.value
            if value is None:
                continue
            coordinate = cell.coordinate
            if coordinate in wanted and coordinate not in found:
                found[coordinate] = value
                remaining -= 1
        if remaining <= 0:
            break
    return found


_SHEET_DATA_END = re.compile(rb"</(?:\w+:)?sheetData\s*>")
_MERGE_REF = re.compile(rb'<(?:\w+:)?mergeCell\s[^>]*?\bref="([A-Za-z]+[0-9]+(?::[A-Za-z]+[0-9]+)?)"')
_CARRY = 64


def _merge_ranges(path: Path, titles: list[str]) -> dict[str, list[tuple[int, int, int, int]]]:
    """Merged ranges (min_row, min_col, max_row, max_col) of each sheet, in document order.

    A sheet part lists its merged ranges after the cell data, so the cell data is streamed past and
    never held: the full workbook load this replaces kept every cell of every sheet in memory.
    """
    from openpyxl.utils.cell import range_boundaries

    book = load_workbook(path, data_only=False, read_only=True, keep_links=False)
    try:
        parts = {sheet.title: str(sheet._worksheet_path).lstrip("/") for sheet in book.worksheets}
    finally:
        book.close()
    ranges: dict[str, list[tuple[int, int, int, int]]] = {}
    with zipfile.ZipFile(path) as archive:
        for title in titles:
            part = parts.get(title)
            if part is None:
                continue
            tail = b""
            after: list[bytes] = []
            seen_end = False
            with archive.open(part) as stream:
                while chunk := stream.read(4 * 1024 * 1024):
                    if seen_end:
                        after.append(chunk)
                        continue
                    data = tail + chunk
                    match = _SHEET_DATA_END.search(data)
                    if match:
                        seen_end = True
                        after.append(data[match.end() :])
                    else:
                        tail = data[-_CARRY:]
            unique: dict[tuple[int, int, int, int], None] = {}
            for reference in _MERGE_REF.finditer(b"".join(after)):
                min_col, min_row, max_col, max_row = range_boundaries(
                    reference.group(1).decode("ascii").upper()
                )
                unique[(min_row, min_col, max_row, max_col)] = None
            ranges[title] = list(unique)
    return ranges


def _merged_header_fills(
    path: Path, existing: list[WorkbookCell], titles: list[str]
) -> list[WorkbookCell]:
    """Carry a merged header cell's value into the cells it covers (P10-04, P10-06).

    Only ranges in a sheet's first two non-empty rows are filled: a merged header names the columns it
    covers. A merged data range is left as read, so one value is never counted twice.
    """

    present = {(item.sheet, item.cell) for item in existing}
    read = set(present)
    by_cell = {(item.sheet, item.cell): item for item in existing}
    rows: dict[str, set[int]] = {}
    for item in existing:
        rows.setdefault(item.sheet, set()).add(_row_of(item.cell))
    merges = _merge_ranges(path, titles)
    fills: list[WorkbookCell] = []
    for title in titles:
        top_rows = set(sorted(rows.get(title, ()))[:2])
        for min_row, min_col, max_row, max_col in merges.get(title, ()):
            if min_row not in top_rows:
                continue
            source = f"{get_column_letter(min_col)}{min_row}"
            if (title, source) not in read:
                continue
            template = by_cell[(title, source)]
            for row in range(min_row, max_row + 1):
                if row not in top_rows:
                    continue
                for column in range(min_col, max_col + 1):
                    coordinate = f"{get_column_letter(column)}{row}"
                    if (title, coordinate) in present:
                        continue
                    fills.append(
                        WorkbookCell(
                            sheet=title,
                            cell=coordinate,
                            value=template.value,
                            formula=template.formula,
                            cached_value=template.cached_value,
                            is_error=template.is_error,
                        )
                    )
                    present.add((title, coordinate))
    return fills


def _row_of(coordinate: str) -> int:
    digits = "".join(ch for ch in coordinate if ch.isdigit())
    return int(digits) if digits else 0


def extract_csv(path: Path) -> tuple[WorkbookCell, ...]:
    """Read a CSV file into the same cell shape as a workbook (one sheet, named 'csv')."""
    results = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for row_index, row in enumerate(reader, start=1):
            for col_index, value in enumerate(row, start=1):
                if value == "":
                    continue
                coordinate = f"{_column_letter(col_index)}{row_index}"
                results.append(
                    WorkbookCell(
                        sheet="csv",
                        cell=coordinate,
                        value=value,
                        formula=None,
                        cached_value=None,
                        is_error=False,
                    )
                )
    return tuple(results)


def _column_letter(index: int) -> str:
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def extract_xls(path: Path) -> tuple[WorkbookCell, ...]:
    """Read a legacy .xls workbook into the same cell shape as xlsx."""
    import xlrd
    book = xlrd.open_workbook(str(path))
    results = []
    for sheet in book.sheets():
        for row_index in range(sheet.nrows):
            for col_index in range(sheet.ncols):
                value = sheet.cell_value(row_index, col_index)
                if value == "" or value is None:
                    continue
                results.append(
                    WorkbookCell(
                        sheet=sheet.name,
                        cell=f"{_column_letter(col_index + 1)}{row_index + 1}",
                        value=value,
                        formula=None,
                        cached_value=None,
                        is_error=False,
                    )
                )
    return tuple(results)


def extract_ods(path: Path) -> tuple[WorkbookCell, ...]:
    """Read an ODS spreadsheet into the same cell shape as xlsx."""
    from odf import opendocument
    from odf.table import Table, TableCell, TableRow
    from odf.text import P

    doc = opendocument.load(str(path))
    results = []
    for table in doc.spreadsheet.getElementsByType(Table):
        name = table.getAttribute("name") or "sheet"
        for row_index, row in enumerate(table.getElementsByType(TableRow), start=1):
            col_index = 0
            for cell in row.getElementsByType(TableCell):
                repeat = 1
                texts = []
                for p in cell.getElementsByType(P):
                    texts.append("".join(t.data for t in p.childNodes if hasattr(t, "data")))
                text = " ".join(texts).strip()
                for _ in range(repeat):
                    col_index += 1
                    if text:
                        results.append(
                            WorkbookCell(
                                sheet=name,
                                cell=f"{_column_letter(col_index)}{row_index}",
                                value=text,
                                formula=None,
                                cached_value=None,
                                is_error=False,
                            )
                        )
    return tuple(results)
