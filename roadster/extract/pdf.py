"""Extract anchored text from locally supplied digital PDFs.

Each page also carries the cheap features the page map needs (size, font sizes, image area, line and
rectangle counts). They cost nothing extra: pdfplumber already has them while the page is open, and
re-opening a page later is the expensive part.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from contracts.models import CoverageRecord


@dataclass(frozen=True)
class Word:
    text: str
    page: int
    bbox: tuple[float, float, float, float]
    size: float = 0.0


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
    width: float = 0.0
    height: float = 0.0
    rotation: int = 0
    font_sizes: tuple[float, ...] = ()
    image_area: float = 0.0
    line_count: int = 0
    rect_count: int = 0
    failed: bool = False


@dataclass(frozen=True)
class PdfResult:
    pages: tuple[Page, ...]
    coverage: CoverageRecord
    error: str | None = None


def extract_pdf(path: Path, page_numbers: Iterable[int] | None = None) -> PdfResult:
    """Read a PDF, or only the 1-based page numbers given.

    A selective read is how the page-level cache avoids work: pages already in the page store are
    never re-read, and the caller assembles the document from the store plus this read.
    """
    wanted = None if page_numbers is None else {int(number) for number in page_numbers}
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
            if wanted is not None and number not in wanted:
                continue
            try:
                extracted_page = _extract_page(page, number)
                if extracted_page.kind in ("raster", "unreadable") and page.images:
                    try:
                        from roadster.extract.ocr import ocr_pdf_page_auto
                        ocr_words = ocr_pdf_page_auto(path, number)
                        if ocr_words:
                            extracted_page = extracted_page.__class__(
                                **{**extracted_page.__dict__, "words": tuple(ocr_words), "characters": tuple(ocr_words), "kind": "text"}
                            )
                    except Exception:
                        pass
                pages.append(extracted_page)
                if pages[-1].kind != "text":
                    unreadable.append(number)
            except Exception:
                unreadable.append(number)
                pages.append(
                    Page(
                        number=number,
                        words=(),
                        kind="unreadable",
                        tables=(),
                        characters=(),
                        width=float(getattr(page, "width", 0.0) or 0.0),
                        height=float(getattr(page, "height", 0.0) or 0.0),
                        failed=True,
                    )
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
            size=float(char.get("size", 0.0) or 0.0),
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
    width = float(getattr(page, "width", 0.0) or 0.0)
    height = float(getattr(page, "height", 0.0) or 0.0)
    image_area = sum(
        max(0.0, float(image.get("x1", 0.0)) - float(image.get("x0", 0.0)))
        * max(0.0, float(image.get("bottom", 0.0)) - float(image.get("top", 0.0)))
        for image in page.images
    )
    return Page(
        number=number,
        words=words,
        kind=kind,
        tables=tuple(tables),
        characters=characters,
        width=width,
        height=height,
        rotation=int(getattr(page, "rotation", 0) or 0),
        font_sizes=tuple(char.size for char in characters if char.size > 0),
        image_area=image_area,
        line_count=len(page.lines),
        rect_count=len(page.rects),
    )
