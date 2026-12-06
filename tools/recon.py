"""Structure-only inventory; never print document names, text or values."""

import argparse
import json
from pathlib import Path

import pdfplumber
from openpyxl import load_workbook


def inventory(paths: list[Path]) -> dict[str, int]:
    counts = dict.fromkeys(
        ("files", "pdf_pages", "text_pages", "ruled_tables", "sheets", "formulas", "errors", "unreadable"), 0
    )
    for path in paths:
        counts["files"] += 1
        try:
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
            else:
                counts["unreadable"] += 1
        except Exception:
            counts["unreadable"] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(inventory(args.paths), sort_keys=True))


if __name__ == "__main__":
    main()
