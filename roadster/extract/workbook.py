"""Read workbook cells without evaluating formulas or running macros."""

from dataclasses import dataclass
from pathlib import Path
import csv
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
