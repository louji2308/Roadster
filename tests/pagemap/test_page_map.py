"""Page map classes, built from PDFs rendered in code (no shipped fixture, no sample content)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from roadster.extract.pdf import extract_pdf
from roadster.pagemap.map import (
    BLANK,
    BROKEN_FONT,
    DIGITAL_TEXT,
    HYBRID_OCR,
    RASTER_DRAWING,
    SCANNED,
    VECTOR_DRAWING,
    build_page_map,
    classify,
    summary,
)


def _document(path: Path, draw, *, pagesize=(612, 792)) -> Path:
    writer = canvas.Canvas(str(path), pagesize=pagesize)
    draw(writer)
    writer.save()
    return path


def _page(path: Path):
    return extract_pdf(path).pages[0]


def _image(width: int, height: int) -> ImageReader:
    buffer = BytesIO()
    Image.new("RGB", (width, height), "black").save(buffer, format="PNG")
    buffer.seek(0)
    return ImageReader(buffer)


def test_digital_text_page(tmp_path: Path) -> None:
    path = _document(
        tmp_path / "digital.pdf", lambda writer: writer.drawString(72, 720, "SCHEDULE B")
    )

    entry = build_page_map("a" * 64, [_page(path)])[0]

    assert entry.page_class == DIGITAL_TEXT
    assert entry.words == 2
    assert entry.chars == 10
    assert entry.heading == "SCHEDULE B"
    assert entry.cost_estimate == "light"
    assert entry.fingerprint is not None


def test_blank_page(tmp_path: Path) -> None:
    path = _document(tmp_path / "blank.pdf", lambda writer: writer.showPage())

    assert classify(_page(path)) == BLANK


def test_image_only_page_is_scanned(tmp_path: Path) -> None:
    def draw(writer):
        writer.drawImage(_image(8, 8), 0, 0, width=612, height=792)

    path = _document(tmp_path / "scan.pdf", draw)

    entry = build_page_map("b" * 64, [_page(path)])[0]

    assert entry.page_class == SCANNED
    assert "image_only_values" in entry.flags
    assert entry.cost_estimate == "heavy"


def test_image_with_text_layer_is_hybrid(tmp_path: Path) -> None:
    def draw(writer):
        writer.drawImage(_image(8, 8), 0, 0, width=612, height=792)
        writer.drawString(72, 720, "CHAINAGE 12+480")

    path = _document(tmp_path / "hybrid.pdf", draw)

    assert classify(_page(path)) == HYBRID_OCR


def test_broken_font_encoding(tmp_path: Path) -> None:
    path = _document(
        tmp_path / "broken.pdf", lambda writer: writer.drawString(72, 720, "(cid:123)")
    )

    entry = build_page_map("c" * 64, [_page(path)])[0]

    assert entry.page_class == BROKEN_FONT
    assert "garbled_text" in entry.flags


def test_vector_drawing_page(tmp_path: Path) -> None:
    def draw(writer):
        for index in range(25):
            writer.line(50 + index * 10, 100, 50 + index * 10, 500)
        writer.drawString(600, 700, "DRAWING NO 1")

    path = _document(tmp_path / "drawing.pdf", draw, pagesize=(1684, 1190))

    entry = build_page_map("d" * 64, [_page(path)])[0]

    assert entry.page_class == VECTOR_DRAWING
    assert "large_page" in entry.flags


def test_raster_drawing_page(tmp_path: Path) -> None:
    def draw(writer):
        writer.drawImage(_image(8, 8), 40, 40, width=400, height=400)
        writer.drawString(72, 720, "PLAN")
        writer.drawString(72, 700, "SECTION")

    path = _document(tmp_path / "raster.pdf", draw)

    assert classify(_page(path)) == RASTER_DRAWING


def test_summary_counts_by_class_and_cost(tmp_path: Path) -> None:
    digital = _document(
        tmp_path / "one.pdf", lambda writer: writer.drawString(72, 720, "SCHEDULE B")
    )
    blank = _document(tmp_path / "two.pdf", lambda writer: writer.showPage())

    entries = build_page_map("e" * 64, [_page(digital), _page(blank)])
    totals = summary(entries)

    assert totals["pages"] == 2
    assert totals["classes"] == {BLANK: 1, DIGITAL_TEXT: 1}
    assert totals["cost"]["light"] == 2
