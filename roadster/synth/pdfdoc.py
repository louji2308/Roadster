"""Minimal deterministic PDF builder: ruled lattice tables, headings, page furniture.

Only the standard PDF fonts are used (Helvetica), so no font is embedded and nothing is
fetched at runtime. Tables are drawn cell by cell on the canvas, which gives exact cell
bounding boxes for the manifest anchors.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass, field
from typing import ClassVar

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from roadster.synth.anchors import Anchor, AnchorSpec, ascii_safe, make_pdf_anchor

rl_config.invariant = 1  # fixed document id and dates: same input -> same bytes

PAGE_W, PAGE_H = A4
MARGIN = 42.0
CONTENT_W = PAGE_W - 2 * MARGIN
BOTTOM_LIMIT = 68.0
HEADER_H = 52.0

BAND = colors.HexColor("#dceeff")
RULE = colors.HexColor("#000000")
WATERMARK = colors.HexColor("#d9d9d9")

FOOTER_NOTE = "SYNTHETIC - generated fixture for testing; not a real DPR. For officer review only."


@dataclass
class RenderedPdf:
    data: bytes
    pages: int
    anchors: list[Anchor] = field(default_factory=list)
    tables: list[dict[str, object]] = field(default_factory=list)


class PdfBuilder:
    """One pass over a document. ``emit=False`` runs the layout without recording anchors."""

    def __init__(
        self,
        doc_id: str,
        title: str,
        revision: str,
        total_pages: int = 0,
        emit: bool = True,
        page_offset_from: int | None = None,
        page_offset: int = 0,
        footer_specs: dict[int, AnchorSpec] | None = None,
    ) -> None:
        self.doc_id = doc_id
        self.title = title
        self.revision = revision
        self.total_pages = total_pages
        self.emit = emit
        self.page_offset_from = page_offset_from
        self.page_offset = page_offset
        self.footer_specs = footer_specs or {}
        self.tables: list[dict[str, object]] = []
        self.anchors: list[Anchor] = []
        self.page = 0
        self.y = 0.0
        self._buf = io.BytesIO()
        # ``pageCompression=0``: Flate streams depend on the zlib build (CPython 3.12
        # links zlib 1.3.1, CPython 3.14 links zlib-ng) and would make the same seed
        # produce different bytes on two supported interpreters. ``invariant=1`` pins
        # the document id, the creation/modification dates and the producer comment.
        self.canvas = canvas.Canvas(
            self._buf, pagesize=A4, pageCompression=0, invariant=1
        )
        self._new_page()

    # -- page furniture -----------------------------------------------------
    def _new_page(self) -> None:
        c = self.canvas
        if self.page:
            c.showPage()
        self.page += 1

        c.saveState()
        c.translate(PAGE_W / 2, PAGE_H / 2)
        c.rotate(32)
        c.setFillColor(WATERMARK)
        c.setFont("Helvetica-Bold", 82)
        c.drawCentredString(0, 0, "SYNTHETIC")
        c.restoreState()

        c.setFillColor(BAND)
        c.rect(0, PAGE_H - HEADER_H, PAGE_W, HEADER_H, stroke=0, fill=1)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(MARGIN, PAGE_H - 26, self.title)
        c.setFont("Helvetica", 8)
        c.drawString(MARGIN, PAGE_H - 40, f"Revision {self.revision}")
        c.setFont("Helvetica-Bold", 9)
        c.drawRightString(PAGE_W - MARGIN, PAGE_H - 26, "SYNTHETIC")

        c.setFont("Helvetica", 7)
        c.drawString(MARGIN, 24, FOOTER_NOTE)
        display = self.page
        if self.page_offset_from is not None and self.page >= self.page_offset_from:
            display = self.page + self.page_offset
        number = f"Page {display}"
        if self.total_pages:
            number = f"Page {display} of {self.total_pages}"
        c.drawRightString(PAGE_W - MARGIN, 24, number)
        spec = self.footer_specs.get(self.page)
        if spec is not None and self.emit:
            width = c.stringWidth(number, "Helvetica", 7)
            self.anchors.append(
                make_pdf_anchor(
                    spec,
                    self.doc_id,
                    self.revision,
                    self.page,
                    (PAGE_W - MARGIN - width, 22, PAGE_W - MARGIN, 31),
                )
            )
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.line(MARGIN, 36, PAGE_W - MARGIN, 36)
        self.y = PAGE_H - HEADER_H - 26

    def _ensure(self, height: float) -> None:
        if self.y - height < BOTTOM_LIMIT:
            self._new_page()

    # -- blocks -------------------------------------------------------------
    def heading(self, text: str, size: float = 12.5) -> None:
        self._ensure(size + 16)
        text = ascii_safe(text)
        self.canvas.setFillColor(colors.black)
        self.canvas.setFont("Helvetica-Bold", size)
        self.canvas.drawString(MARGIN, self.y - size, text)
        self.y -= size + 10

    def paragraph(self, text: str, size: float = 9.0, leading: float = 12.0) -> None:
        words = ascii_safe(text).split()
        line = ""
        self.canvas.setFont("Helvetica", size)
        self.canvas.setFillColor(colors.black)
        for word in words:
            candidate = f"{line} {word}".strip()
            if self.canvas.stringWidth(candidate, "Helvetica", size) <= CONTENT_W:
                line = candidate
                continue
            self._ensure(leading)
            self.canvas.drawString(MARGIN, self.y - size, line)
            self.y -= leading
            line = word
        if line:
            self._ensure(leading)
            self.canvas.drawString(MARGIN, self.y - size, line)
            self.y -= leading
        self.y -= 6

    def note(self, text: str, size: float = 8.0) -> None:
        self._ensure(size + 10)
        text = ascii_safe(text)
        self.canvas.setFont("Helvetica-Oblique", size)
        self.canvas.setFillColor(colors.black)
        self.canvas.drawString(MARGIN, self.y - size, text)
        self.y -= size + 8

    def spacer(self, height: float = 10.0) -> None:
        self._ensure(height)
        self.y -= height

    def page_break(self) -> None:
        self._new_page()

    def table(
        self,
        headers: list[str] | None,
        rows: list[list[str]],
        widths: list[float],
        anchors: dict[tuple[int, int], AnchorSpec] | None = None,
        font_size: float = 8.0,
        row_h: float = 15.0,
        align_right: set[int] | None = None,
    ) -> None:
        anchors = anchors or {}
        align_right = align_right or set()
        if abs(sum(widths) - CONTENT_W) > 0.6:
            raise ValueError(f"table widths must sum to {CONTENT_W:.2f}, got {sum(widths):.2f}")

        header_h = row_h + 2
        segment_page = self.page
        segment_top = self.y
        if headers:
            self._ensure(header_h + row_h)
            self._draw_band(headers, widths, font_size, header_h, bold=True)
        for index, row in enumerate(rows):
            if len(row) != len(widths):
                raise ValueError(f"row {index} has {len(row)} cells, expected {len(widths)}")
            if self.y - row_h < BOTTOM_LIMIT:
                self._record_table(segment_page, segment_top, index, len(widths))
                self._new_page()
                segment_page = self.page
                segment_top = self.y
                if headers:
                    self._draw_band(headers, widths, font_size, header_h, bold=True)
            self._draw_row(row, widths, font_size, row_h, index, anchors, align_right)
        self._record_table(segment_page, segment_top, len(rows), len(widths))
        self.y -= 10

    def _record_table(self, page: int, top: float, rows: int, cols: int) -> None:
        if not self.emit or rows == 0:
            return
        self.tables.append(
            {
                "doc_id": self.doc_id,
                "page": page,
                "rows": rows,
                "cols": cols,
                "bbox": (
                    round(MARGIN, 2),
                    round(self.y, 2),
                    round(MARGIN + CONTENT_W, 2),
                    round(top, 2),
                ),
            }
        )

    def keyvalue(self, pairs: list[tuple[str, str]]) -> None:
        for label, value in pairs:
            self._ensure(14)
            self.canvas.setFont("Helvetica-Bold", 9)
            self.canvas.drawString(MARGIN, self.y - 9, label)
            self.canvas.setFont("Helvetica", 9)
            self.canvas.drawString(MARGIN + 150, self.y - 9, value)
            self.y -= 14
        self.y -= 4

    # -- primitives ---------------------------------------------------------
    def _draw_band(
        self, cells: list[str], widths: list[float], font_size: float, height: float, bold: bool
    ) -> None:
        c = self.canvas
        top = self.y
        bottom = top - height
        x = MARGIN
        c.setFillColor(BAND)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        for _cell, width in zip(cells, widths, strict=True):
            c.rect(x, bottom, width, height, stroke=1, fill=1)
            x += width
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", font_size)
        x = MARGIN
        for cell, width in zip(cells, widths, strict=True):
            c.drawString(
                x + 3,
                bottom + (height - font_size) / 2 + 1.2,
                _fit(c, cell, width - 6, font_size, "Helvetica-Bold"),
            )
            x += width
        self.y = bottom

    def _draw_row(
        self,
        cells: list[str],
        widths: list[float],
        font_size: float,
        row_h: float,
        index: int,
        anchors: dict[tuple[int, int], AnchorSpec],
        align_right: set[int],
    ) -> None:
        c = self.canvas
        top = self.y
        bottom = top - row_h
        x = MARGIN
        c.setFont("Helvetica", font_size)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.4)
        c.setFillColor(colors.black)
        for col, (cell, width) in enumerate(zip(cells, widths, strict=True)):
            c.rect(x, bottom, width, row_h, stroke=1, fill=0)
            text = _fit(c, cell, width - 6, font_size)
            if col in align_right:
                c.drawRightString(x + width - 3, bottom + (row_h - font_size) / 2 + 1.2, text)
            else:
                c.drawString(x + 3, bottom + (row_h - font_size) / 2 + 1.2, text)
            spec = anchors.get((index, col))
            if spec is not None and self.emit:
                self.anchors.append(
                    make_pdf_anchor(
                        spec, self.doc_id, self.revision, self.page, (x, bottom, x + width, top)
                    )
                )
            x += width
        self.y = bottom

    def finish(self) -> bytes:
        self.canvas.showPage()
        self.canvas.save()
        return self._buf.getvalue()


def _fit(c: canvas.Canvas, text: str, width: float, size: float, font: str = "Helvetica") -> str:
    """Truncate to the cell width. ASCII only, so measured width equals drawn width."""
    text = ascii_safe(text)
    if c.stringWidth(text, font, size) <= width:
        return text
    trimmed = text
    while trimmed and c.stringWidth(trimmed + "...", font, size) > width:
        trimmed = trimmed[:-1]
    return (trimmed.rstrip() + "...") if trimmed else text[:1]


class PdfDocument:
    """A document defined by a ``body`` method; built in two passes for ``Page N of M``."""

    #: Printed page total, when it differs from the number of sheets in the extract.
    printed_total: int | None = None
    page_offset_from: int | None = None
    page_offset: int = 0
    FOOTER_SPECS: ClassVar[dict[int, AnchorSpec]] = {}
    footer_specs: dict[int, AnchorSpec]

    def __init__(self, doc_id: str, title: str, revision: str = "R0") -> None:
        self.doc_id = doc_id
        self.title = title
        self.revision = revision
        self.footer_specs = dict(type(self).FOOTER_SPECS)

    def body(self, builder: PdfBuilder) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    def build(self) -> RenderedPdf:
        counter = PdfBuilder(self.doc_id, self.title, self.revision, emit=False)
        counter.page_offset_from = self.page_offset_from
        counter.page_offset = self.page_offset
        self.body(counter)
        total = counter.page
        builder = PdfBuilder(
            self.doc_id,
            self.title,
            self.revision,
            total_pages=self.printed_total or total,
            page_offset_from=self.page_offset_from,
            page_offset=self.page_offset,
            footer_specs=self.footer_specs,
        )
        self.body(builder)
        return RenderedPdf(
            data=builder.finish(),
            pages=builder.page,
            anchors=builder.anchors,
            tables=builder.tables,
        )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
