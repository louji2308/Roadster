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
    # OCR (D-52): `ocr` marks a page read by OCR; `second_words` is the second engine's read of it.
    ocr: bool = False
    ocr_engine: str = ""
    second_words: tuple[Word, ...] = ()
    ocr_errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class PdfResult:
    pages: tuple[Page, ...]
    coverage: CoverageRecord
    error: str | None = None


def _table_columns(table: Table) -> int:
    if not table.cells:
        return 0
    return max(cell.column + (cell.column_span or 1) for cell in table.cells)


def stitch_cross_page_tables(pages: list[Page]) -> list[Page]:
    """Merge a table that continues on the next page into the previous page's table.

    A trailing table on page N and a leading table on page N+1 are stitched when they
    share the same column count. Rows of the second table are offset so they do not
    collide with the first table's rows.
    """
    if len(pages) < 2:
        return pages
    result: list[Page] = [pages[0]]
    for page in pages[1:]:
        prev = result[-1]
        if prev.tables and page.tables:
            prev_table = prev.tables[-1]
            next_table = page.tables[0]
            if _table_columns(prev_table) == _table_columns(next_table) and _table_columns(prev_table) > 0:
                max_row = max((c.row for c in prev_table.cells), default=-1)
                offset = max_row + 1
                merged_cells = list(prev_table.cells) + [
                    Cell(
                        row=c.row + offset,
                        column=c.column,
                        text=c.text,
                        bbox=c.bbox,
                        row_span=c.row_span,
                        column_span=c.column_span,
                    )
                    for c in next_table.cells
                ]
                merged_table = Table(cells=tuple(merged_cells))
                new_prev_tables = [*list(prev.tables[:-1]), merged_table]
                new_prev = prev.__class__(**{**prev.__dict__, "tables": tuple(new_prev_tables)})
                result[-1] = new_prev
                # remove the stitched table from the current page
                remaining = page.tables[1:]
                new_page = page.__class__(**{**page.__dict__, "tables": remaining})
                result.append(new_page)
                continue
        result.append(page)
    return result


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
                    from roadster.extract.ocr import PRIMARY_ENGINE as PRIMARY_OCR
                    from roadster.extract.ocr import SECOND_ENGINE as SECOND_OCR
                    from roadster.extract.ocr import ocr_pdf_page_reads

                    reads = ocr_pdf_page_reads(path, number)
                    if reads.primary or reads.second:
                        primary_engine = PRIMARY_OCR if reads.primary else SECOND_OCR
                        primary = reads.primary or reads.second
                        second = reads.second if reads.primary else ()
                        extracted_page = extracted_page.__class__(
                            **{
                                **extracted_page.__dict__,
                                "words": primary,
                                "characters": primary,
                                "kind": "text",
                                "ocr": True,
                                "ocr_engine": primary_engine,
                                "second_words": second,
                                "ocr_errors": reads.errors,
                            }
                        )
                    else:
                        extracted_page = extracted_page.__class__(
                            **{**extracted_page.__dict__, "ocr_errors": reads.errors}
                        )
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
    pages = stitch_cross_page_tables(pages)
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
