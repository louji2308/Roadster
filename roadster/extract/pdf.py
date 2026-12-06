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
    row_span: int
    column_span: int


@dataclass(frozen=True)
class Table:
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class Page:
    number: int
    words: tuple[Word, ...]
    kind: str
    tables: tuple[Table, ...]
    characters: tuple[Word, ...]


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
                pages.append(
                    Page(number=number, words=(), kind="unreadable", tables=(), characters=())
                )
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
    characters = tuple(
        Word(
            text=char["text"],
            page=number,
            bbox=(char["x0"], char["top"], char["x1"], char["bottom"]),
        )
        for char in page.chars
    )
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
        xs = sorted({coordinate for cell in table.cells for coordinate in (cell[0], cell[2])})
        ys = sorted({coordinate for cell in table.cells for coordinate in (cell[1], cell[3])})
        for row_index, row in enumerate(table.rows):
            for col_index, bbox in enumerate(row.cells):
                if bbox is not None:
                    cells.append(
                        Cell(
                            row=ys.index(bbox[1]),
                            column=xs.index(bbox[0]),
                            text=extracted[row_index][col_index] or "",
                            bbox=bbox,
                            row_span=ys.index(bbox[3]) - ys.index(bbox[1]),
                            column_span=xs.index(bbox[2]) - xs.index(bbox[0]),
                        )
                    )
        tables.append(Table(cells=tuple(cells)))
    return Page(number=number, words=words, kind=kind, tables=tuple(tables), characters=characters)
