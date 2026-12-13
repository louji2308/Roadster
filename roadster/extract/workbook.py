"""Read workbook cells without evaluating formulas or running macros."""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


@dataclass(frozen=True)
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
        for sheet in formulas:
            cache_sheet = cached[sheet.title]
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.value is None:
                        continue
                    formula = cell.value if cell.data_type == "f" else None
                    results.append(
                        WorkbookCell(
                            sheet=sheet.title,
                            cell=cell.coordinate,
                            value=None if formula else cell.value,
                            formula=formula,
                            cached_value=cache_sheet[cell.coordinate].value if formula else None,
                            is_error=cell.data_type == "e",
                        )
                    )
        results.extend(_merged_header_fills(path, results))
        return tuple(results)
    finally:
        formulas.close()
        cached.close()


def _merged_header_fills(path: Path, existing: list[WorkbookCell]) -> list[WorkbookCell]:
    """Carry a merged header cell's value into the cells it covers (P10-04, P10-06).

    Only ranges in a sheet's first two non-empty rows are filled: a merged header names the columns it
    covers. A merged data range is left as read, so one value is never counted twice.
    """

    present = {(item.sheet, item.cell) for item in existing}
    by_sheet: dict[str, list[WorkbookCell]] = {}
    for item in existing:
        by_sheet.setdefault(item.sheet, []).append(item)
    workbook = load_workbook(path, data_only=False)
    fills: list[WorkbookCell] = []
    try:
        for sheet in workbook.worksheets:
            rows_with_data = sorted({_row_of(item.cell) for item in by_sheet.get(sheet.title, [])})
            top_rows = set(rows_with_data[:2])
            for merged in sheet.merged_cells.ranges:
                if merged.min_row not in top_rows:
                    continue
                source = sheet.cell(row=merged.min_row, column=merged.min_col)
                value = source.value
                if value is None or (sheet.title, source.coordinate) not in present:
                    continue
                template = next(item for item in existing if (item.sheet, item.cell) == (sheet.title, source.coordinate))
                for row in range(merged.min_row, merged.max_row + 1):
                    if row not in top_rows:
                        continue
                    for column in range(merged.min_col, merged.max_col + 1):
                        coordinate = sheet.cell(row=row, column=column).coordinate
                        if (sheet.title, coordinate) in present:
                            continue
                        fills.append(
                            WorkbookCell(
                                sheet=sheet.title,
                                cell=coordinate,
                                value=template.value,
                                formula=template.formula,
                                cached_value=template.cached_value,
                                is_error=template.is_error,
                            )
                        )
                        present.add((sheet.title, coordinate))
    finally:
        workbook.close()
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
