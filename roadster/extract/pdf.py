"""Extract anchored text from locally supplied digital PDFs."""

from dataclasses import dataclass
from pathlib import Path

import pdfplumber

from contracts.models import CoverageRecord


@dataclass(frozen=True)
class Word:
    text: str
    page: int
    bbox: tuple[float, float, float, float]


@dataclass(frozen=True)
class Cell:
    row: int
    column: int
    text: str
    bbox: tuple[float, float, float, float]


@dataclass(frozen=True)
class Table:
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class Page:
    number: int
    words: tuple[Word, ...]
    kind: str
    tables: tuple[Table, ...]


@dataclass(frozen=True)
class PdfResult:
    pages: tuple[Page, ...]
    coverage: CoverageRecord
    error: str | None = None


def extract_pdf(path: Path) -> PdfResult:
    pages: list[Page] = []
    unreadable: list[int] = []
    try:
        pdf = pdfplumber.open(path)
    except Exception:
        return PdfResult(
            pages=(),
            coverage=CoverageRecord(
                rule_id="extraction", eligible=1, checked=0, unassessed=1, reviewed=0
            ),
            error="UNREADABLE",
        )
    with pdf:
        for number, page in enumerate(pdf.pages, 1):
            try:
                pages.append(_extract_page(page, number))
                if pages[-1].kind != "text":
                    unreadable.append(number)
            except Exception:
                unreadable.append(number)
                pages.append(Page(number=number, words=(), kind="unreadable", tables=()))
    return PdfResult(
        pages=tuple(pages),
        coverage=CoverageRecord(
            rule_id="extraction",
            eligible=len(pages),
            checked=len(pages) - len(unreadable),
            unassessed=len(unreadable),
            reviewed=0,
            unreadable_pages=unreadable,
        ),
    )


def _extract_page(page, number: int) -> Page:
    words = tuple(
        Word(
            text=word["text"],
            page=number,
            bbox=(word["x0"], word["top"], word["x1"], word["bottom"]),
        )
        for word in page.extract_words()
    )
    kind = "text" if words else "raster" if page.images else "unreadable"
    tables = []
    for table in page.find_tables():
        extracted = table.extract()
        cells = []
        for row_index, row in enumerate(table.rows):
            for col_index, bbox in enumerate(row.cells):
                if bbox is not None:
                    cells.append(
                        Cell(
                            row=row_index,
                            column=col_index,
                            text=extracted[row_index][col_index] or "",
                            bbox=bbox,
                        )
                    )
        tables.append(Table(cells=tuple(cells)))
    return Page(number=number, words=words, kind=kind, tables=tuple(tables))
