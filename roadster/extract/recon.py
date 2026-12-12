"""Child-side structure-only inspection for a single PDF or workbook."""

from pathlib import Path

import pdfplumber
from openpyxl import load_workbook


def inspect_structure(path: Path) -> dict[str, int]:
    counts = dict.fromkeys(
        ("pdf_pages", "text_pages", "ruled_tables", "sheets", "formulas", "errors"), 0
    )
    if path.suffix.lower() == ".pdf":
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                counts["pdf_pages"] += 1
                counts["text_pages"] += int(bool(page.chars))
                counts["ruled_tables"] += len(page.find_tables())
    elif path.suffix.lower() == ".xlsx":
        book = load_workbook(path, data_only=False, read_only=True, keep_links=False)
        try:
            counts["sheets"] += len(book.sheetnames)
            for sheet in book:
                for row in sheet.iter_rows():
                    for cell in row:
                        counts["formulas"] += int(cell.data_type == "f")
                        counts["errors"] += int(cell.data_type == "e")
        finally:
            book.close()
    elif path.suffix.lower() == ".xls":
        import xlrd
        book = xlrd.open_workbook(str(path))
        counts["sheets"] += book.nsheets
    elif path.suffix.lower() == ".ods":
        from odf import opendocument
        from odf.table import Table
        doc = opendocument.load(str(path))
        counts["sheets"] += len(doc.spreadsheet.getElementsByType(Table))
    elif path.suffix.lower() == ".csv":
        import csv
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            counts["sheets"] += 1
            for _row in csv.reader(handle):
                pass
    else:
        raise ValueError("unsupported document")
    return counts
