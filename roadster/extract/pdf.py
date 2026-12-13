"""Extract anchored text from locally supplied digital PDFs.

Each page also carries the cheap features the page map needs (size, font sizes, image area, line and
rectangle counts). They cost nothing extra: pdfplumber already has them while the page is open, and
re-opening a page later is the expensive part.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pdfplumber

if TYPE_CHECKING:  # the child process never imports pydantic: it is most of its start-up time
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
    # True when the grid was inferred from how words line up, because the page draws no ruling.
    inferred: bool = False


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
                merged_table = Table(
                    cells=tuple(merged_cells), inferred=prev_table.inferred or next_table.inferred
                )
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


@dataclass(frozen=True)
class PagesRead:
    """What one read of a PDF produced, before any pydantic model is built."""

    pages: tuple[Page, ...]
    unreadable: tuple[int, ...]
    opened: bool


def read_pages(
    path: Path, page_numbers: Iterable[int] | None = None, *, stitch: bool = True
) -> PagesRead:
    """Read a PDF, or only the 1-based page numbers given.

    A selective read is how the page-level cache avoids work: pages already in the page store are
    never re-read, and the caller assembles the document from the store plus this read.

    `stitch=False` returns each page as read. The page reader stores pages that way and stitches once
    on the assembled document, so how a document is cut into chunks can never change a table.
    """
    wanted = None if page_numbers is None else {int(number) for number in page_numbers}
    pages: list[Page] = []
    unreadable: list[int] = []
    try:
        pdf = pdfplumber.open(path)
    except Exception:
        return PagesRead(pages=(), unreadable=(), opened=False)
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
    if stitch:
        pages = stitch_cross_page_tables(pages)
    return PagesRead(pages=tuple(pages), unreadable=tuple(unreadable), opened=True)


def _word_dict(word: Word) -> dict[str, Any]:
    return {"text": word.text, "page": word.page, "bbox": word.bbox, "size": word.size}


def _cell_dict(cell: Cell) -> dict[str, Any]:
    return {
        "row": cell.row,
        "column": cell.column,
        "text": cell.text,
        "bbox": cell.bbox,
        "row_span": cell.row_span,
        "column_span": cell.column_span,
    }


def page_to_dict(page: Page) -> dict[str, Any]:
    """The page as plain JSON-ready data; the same content as `dataclasses.asdict(page)`.

    `asdict` copies every value recursively and is the slowest step of moving a page: a text page holds
    thousands of characters. This builds the dictionaries directly.
    """
    return {
        "number": page.number,
        "words": [_word_dict(word) for word in page.words],
        "kind": page.kind,
        "tables": [
            {"cells": [_cell_dict(cell) for cell in table.cells], "inferred": table.inferred}
            for table in page.tables
        ],
        "characters": [_word_dict(char) for char in page.characters],
        "width": page.width,
        "height": page.height,
        "rotation": page.rotation,
        "font_sizes": list(page.font_sizes),
        "image_area": page.image_area,
        "line_count": page.line_count,
        "rect_count": page.rect_count,
        "failed": page.failed,
        "ocr": page.ocr,
        "ocr_engine": page.ocr_engine,
        "second_words": [_word_dict(word) for word in page.second_words],
        "ocr_errors": list(page.ocr_errors),
    }


def count_pages(path: Path) -> int | None:
    """The number of pages pdfplumber sees, or None when the file does not open."""
    try:
        with pdfplumber.open(path) as pdf:
            return len(pdf.pages)
    except Exception:
        return None


def extract_pdf(path: Path, page_numbers: Iterable[int] | None = None) -> PdfResult:
    """Read a PDF (or the given 1-based pages) into a `PdfResult` with its coverage record."""
    from contracts.models import CoverageRecord

    read = read_pages(path, page_numbers)
    if not read.opened:
        return PdfResult(
            pages=(),
            coverage=CoverageRecord(
                rule_id="extraction", eligible=1, checked=0, unassessed=1, reviewed=0
            ),
            error="UNREADABLE",
        )
    return PdfResult(
        pages=read.pages,
        coverage=CoverageRecord(
            rule_id="extraction",
            eligible=len(read.pages),
            checked=len(read.pages) - len(read.unreadable),
            unassessed=len(read.unreadable),
            reviewed=0,
            unreadable_pages=list(read.unreadable),
        ),
    )


# -- table text ---------------------------------------------------------------------------------


class CharIndex:
    """Page characters sorted by vertical middle, so the characters inside a box are found by
    binary search instead of a scan of the whole page.

    pdfplumber's `Table.extract` filters every character of the page once per row and again once
    per cell: rows x characters tests. A character belongs to a box when its middle lies in it,
    `x0 <= h_mid < x1` and `top <= v_mid < bottom`. Sorting the vertical middles once turns each
    row into two bisections plus a filter of the few characters in that band. Characters come back
    in page order, as the scan returned them, so the text is the same.
    """

    def __init__(self, chars: Sequence[dict[str, Any]]) -> None:
        self.chars = chars
        self.h_mid = [(char["x0"] + char["x1"]) / 2 for char in chars]
        self.v_mid = [(char["top"] + char["bottom"]) / 2 for char in chars]
        self.usable = all(isfinite(value) for value in self.h_mid) and all(
            isfinite(value) for value in self.v_mid
        )
        order = sorted(range(len(chars)), key=self.v_mid.__getitem__)
        self._order = order
        self._sorted_v = [self.v_mid[index] for index in order]

    def inside(
        self, bbox: tuple[float, float, float, float], among: Sequence[int] | None = None
    ) -> list[int]:
        """Indexes (page order) of the characters whose middle is inside `bbox`."""
        x0, top, x1, bottom = bbox
        h_mid = self.h_mid
        if among is None:
            low = bisect_left(self._sorted_v, top)
            high = bisect_left(self._sorted_v, bottom)
            band = sorted(self._order[low:high])
        else:
            band = [index for index in among if top <= self.v_mid[index] < bottom]
        return [index for index in band if x0 <= h_mid[index] < x1]


def table_text(rows: Sequence[Any], index: CharIndex) -> list[list[str | None]]:
    """The text of every cell of a pdfplumber table's rows; equal to `table.extract()`, by index."""
    from pdfplumber.utils import extract_text

    text: list[list[str | None]] = []
    for row in rows:
        in_row = index.inside(row.bbox)
        values: list[str | None] = []
        for cell in row.cells:
            if cell is None:
                values.append(None)
                continue
            members = index.inside(cell, in_row)
            values.append(extract_text([index.chars[i] for i in members]) if members else "")
        text.append(values)
    return text


# Borderless tables (D-63). A table drawn with no ruling has no lines for the lattice reader to find.
# Words that line up in columns are read instead, but only where three tests agree, so that prose,
# drawings and letters stay without tables.
COLUMN_GAP = 12.0  # points between two words that belong to different columns; a space is about 3
LINE_TOLERANCE = 2.0
MIN_COLUMNAR_LINES = 3
MIN_GRID_COLUMNS = 3
MIN_GRID_ROWS = 3
FULL_ROW_SHARE = 0.8
MAX_MEDIAN_CELL = 40
BOUNDARY_GAP = 0.6  # of the character size: the space that must separate two cells of a row
_TEXT_GRID = {"vertical_strategy": "text", "horizontal_strategy": "text"}


def has_columnar_lines(words: Sequence[Word]) -> bool:
    """Cheap test before the text reader runs: at least three lines split into three or more
    word groups by wide gaps. Justified prose has gaps of a few points and never passes."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda item: (item.bbox[1], item.bbox[0])):
        if lines and abs(lines[-1][0].bbox[1] - word.bbox[1]) <= LINE_TOLERANCE:
            lines[-1].append(word)
        else:
            lines.append([word])
    columnar = 0
    for line in lines:
        groups = 1
        ordered = sorted(line, key=lambda item: item.bbox[0])
        for before, after in pairwise(ordered):
            if after.bbox[0] - before.bbox[2] >= COLUMN_GAP:
                groups += 1
        if groups >= MIN_GRID_COLUMNS:
            columnar += 1
    return columnar >= MIN_COLUMNAR_LINES


def accept_grid(rows: Sequence[Sequence[str]]) -> bool:
    """The guard on an inferred grid: enough rows and columns, nearly every row filled across, and
    short cells (a prose line cut into columns has long ones)."""
    if len(rows) < MIN_GRID_ROWS:
        return False
    width = max(len(row) for row in rows)
    if width < MIN_GRID_COLUMNS:
        return False
    full = sum(1 for row in rows if sum(1 for text in row if text.strip()) >= max(2, width - 1))
    if full / len(rows) < FULL_ROW_SHARE:
        return False
    lengths = sorted(len(text.strip()) for row in rows for text in row if text.strip())
    return bool(lengths) and lengths[len(lengths) // 2] <= MAX_MEDIAN_CELL


def _text_grid(page: Any) -> Table | None:
    """One inferred table from the page's aligned words, or None when the guard refuses it."""
    from pdfplumber.utils import extract_text

    candidates = page.find_tables(_TEXT_GRID)
    if len(candidates) != 1:
        return None
    chars = [char for char in page.chars if isfinite(char["x0"]) and isfinite(char["x1"])]
    rows: list[list[tuple[tuple[float, float, float, float], str]]] = []
    for row in candidates[0].rows:
        top, bottom = row.bbox[1], row.bbox[3]
        band = sorted(
            (char for char in chars if top <= (char["top"] + char["bottom"]) / 2 < bottom),
            key=lambda char: char["x0"],
        )
        boxes = [bbox for bbox in row.cells if bbox is not None]
        if not boxes or not band:
            continue
        boxes = _widen_ends(boxes, band)
        if _splits_a_word(boxes, band):
            return None
        values = [
            extract_text([c for c in band if box[0] <= (c["x0"] + c["x1"]) / 2 < box[2]])
            for box in boxes
        ]
        if any(value.strip() for value in values):
            rows.append(list(zip(boxes, values, strict=True)))
    if not accept_grid([[value for _, value in row] for row in rows]):
        return None
    xs = sorted({box[0] for row in rows for box, _ in row})
    column_at = {x: position for position, x in enumerate(xs)}
    cells = [
        Cell(
            row=row_number,
            column=column_at[box[0]],
            text=value,
            bbox=box,
            row_span=1,
            column_span=1,
        )
        for row_number, row in enumerate(rows)
        for box, value in row
    ]
    return Table(cells=tuple(cells), inferred=True)


def _splits_a_word(
    boxes: list[tuple[float, float, float, float]], band: list[dict[str, Any]]
) -> bool:
    """True when a cell boundary of the row falls between two characters that sit almost touching.

    That is a word cut in two by a column edge (letter-spaced titles, contents pages), so the grid is
    refused: an unread table is better than one whose words are broken.
    """
    previous: tuple[int, dict[str, Any]] | None = None
    for char in band:
        middle = (char["x0"] + char["x1"]) / 2
        owner = next((i for i, box in enumerate(boxes) if box[0] <= middle < box[2]), None)
        if owner is None:
            continue
        if previous is not None and previous[0] != owner:
            size = float(char.get("size", 0.0) or 0.0)
            if char["x0"] - previous[1]["x1"] < BOUNDARY_GAP * size:
                return True
        previous = (owner, char)
    return False


def _widen_ends(
    boxes: list[tuple[float, float, float, float]], band: list[dict[str, Any]]
) -> list[tuple[float, float, float, float]]:
    """Let the first and last cell of a row reach the words that touch them.

    The text reader sets its outer edges from words that line up, so a longer header or value can
    stick out past them and would lose its tail. Text is followed outward only while the gap to the
    next character is smaller than a column gap, so a note far to the side is not taken in.
    """
    first, last = boxes[0], boxes[-1]
    right = last[2]
    for char in band:
        if (char["x0"] + char["x1"]) / 2 >= last[0] and char["x0"] - right < COLUMN_GAP:
            right = max(right, char["x1"])
    left = first[0]
    for char in reversed(band):
        if (char["x0"] + char["x1"]) / 2 < first[2] and left - char["x1"] < COLUMN_GAP:
            left = min(left, char["x0"])
    widened = list(boxes)
    widened[-1] = (last[0], last[1], right, last[3])
    widened[0] = (left, first[1], widened[0][2] if len(boxes) > 1 else right, first[3])
    return widened


def _extract_page(page: Any, number: int) -> Page:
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
    found = page.find_tables()
    if not found and has_columnar_lines(words):
        # No ruling on this page. Words that line up in columns are read as an inferred grid, and
        # only where the grid passes the guard; the table is marked `inferred` (D-63).
        inferred = _text_grid(page)
        if inferred is not None:
            tables.append(inferred)
    index = CharIndex(page.chars) if found else None
    for table in found:
        # A page with a character whose position is not a finite number is read the way
        # pdfplumber reads it, by its own scan: the index is only used where it is exact.
        rows = table.rows
        extracted = table_text(rows, index) if index is not None and index.usable else table.extract()
        cells = []
        xs = sorted({coordinate for cell in table.cells for coordinate in (cell[0], cell[2])})
        ys = sorted({coordinate for cell in table.cells for coordinate in (cell[1], cell[3])})
        x_at = {coordinate: position for position, coordinate in enumerate(xs)}
        y_at = {coordinate: position for position, coordinate in enumerate(ys)}
        for row_index, row in enumerate(rows):
            for col_index, bbox in enumerate(row.cells):
                if bbox is not None:
                    cells.append(
                        Cell(
                            row=y_at[bbox[1]],
                            column=x_at[bbox[0]],
                            text=extracted[row_index][col_index] or "",
                            bbox=bbox,
                            row_span=y_at[bbox[3]] - y_at[bbox[1]],
                            column_span=x_at[bbox[2]] - x_at[bbox[0]],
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
