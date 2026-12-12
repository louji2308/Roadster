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
        return tuple(results)
    finally:
        formulas.close()
        cached.close()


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
