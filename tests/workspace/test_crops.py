"""Evidence crops: the cited region is rendered from the document's own page, or refused with a reason.

The PDFs here are generated in the test with reportlab, so no shipped document is needed.
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from contracts.models import Anchor, PdfLocation, SheetLocation
from PIL import Image
from reportlab.pdfgen import canvas
from roadster.workspace.crops import CropError, SourceDocument, page_crop, sha256_file

PAGE_WIDTH = 612.0
PAGE_HEIGHT = 792.0
BOX = (72.0, 96.0, 300.0, 120.0)


def _pdf(path: Path, pages: int = 1) -> Path:
    pdf = canvas.Canvas(str(path), pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    for number in range(pages):
        pdf.setFont("Helvetica", 12)
        pdf.drawString(BOX[0], PAGE_HEIGHT - BOX[3], f"Schedule value page {number + 1}")
        pdf.showPage()
    pdf.save()
    return path


def _anchor(page: int = 1, bbox: tuple[float, float, float, float] = BOX) -> Anchor:
    return Anchor(
        doc_id="DOC-A",
        revision="R1",
        location=PdfLocation(page=page, bbox=bbox),
        extractor="pdfplumber",
        confidence=1.0,
    )


def _source(path: Path) -> SourceDocument:
    return SourceDocument("DOC-A", path, sha256_file(path))


def test_crop_is_the_cited_region_at_150_dpi(tmp_path: Path) -> None:
    source = _source(_pdf(tmp_path / "doc.pdf"))
    png = page_crop(_anchor(), source, tmp_path / "cache")
    image = Image.open(io.BytesIO(png))
    assert image.format == "PNG"
    expected_width = (BOX[2] - BOX[0] + 12) * 150 / 72
    expected_height = (BOX[3] - BOX[1] + 12) * 150 / 72
    assert abs(image.width - expected_width) <= 3
    assert abs(image.height - expected_height) <= 3


def test_crop_is_cached_under_the_given_folder(tmp_path: Path) -> None:
    source = _source(_pdf(tmp_path / "doc.pdf"))
    cache = tmp_path / "cache"
    first = page_crop(_anchor(), source, cache)
    assert len(list(cache.glob("*.png"))) == 1
    assert page_crop(_anchor(), source, cache) == first


def test_a_different_region_is_a_different_crop(tmp_path: Path) -> None:
    source = _source(_pdf(tmp_path / "doc.pdf"))
    cache = tmp_path / "cache"
    page_crop(_anchor(), source, cache)
    page_crop(_anchor(bbox=(72.0, 200.0, 200.0, 220.0)), source, cache)
    assert len(list(cache.glob("*.png"))) == 2


def test_page_past_the_end_is_refused_with_the_count(tmp_path: Path) -> None:
    source = _source(_pdf(tmp_path / "doc.pdf", pages=2))
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(page=5), source, tmp_path / "cache")
    assert refused.value.code == "PAGE_NOT_IN_DOCUMENT"
    assert "2 page(s)" in refused.value.message


def test_region_with_no_area_on_the_page_is_refused(tmp_path: Path) -> None:
    source = _source(_pdf(tmp_path / "doc.pdf"))
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(bbox=(0.0, 0.0, 0.0, 0.0)), source, tmp_path / "cache")
    assert refused.value.code == "BBOX_OUTSIDE_PAGE"


def test_region_beyond_the_page_edge_is_refused(tmp_path: Path) -> None:
    source = _source(_pdf(tmp_path / "doc.pdf"))
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(bbox=(600.0, 100.0, 900.0, 120.0)), source, tmp_path / "cache")
    assert refused.value.code == "BBOX_OUTSIDE_PAGE"


def test_workbook_cell_has_no_page_to_crop(tmp_path: Path) -> None:
    anchor = Anchor(
        doc_id="DOC-A",
        revision="R1",
        location=SheetLocation(sheet="Items", cell="I6"),
        extractor="openpyxl",
        confidence=1.0,
    )
    with pytest.raises(CropError) as refused:
        page_crop(anchor, None, tmp_path / "cache")
    assert refused.value.code == "NOT_A_PAGE"
    assert "workbook cell" in refused.value.message


def test_a_workbook_document_is_not_cropped(tmp_path: Path) -> None:
    workbook = tmp_path / "doc.xlsx"
    workbook.write_bytes(b"not a pdf")
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(), _source(workbook), tmp_path / "cache")
    assert refused.value.code == "NOT_A_PAGE"


def test_a_cited_document_absent_from_the_run_is_refused(tmp_path: Path) -> None:
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(), None, tmp_path / "cache")
    assert refused.value.code == "DOCUMENT_MISSING"


def test_a_document_deleted_from_the_package_is_refused(tmp_path: Path) -> None:
    gone = tmp_path / "gone.pdf"
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(), SourceDocument("DOC-A", gone, "0" * 64), tmp_path / "cache")
    assert refused.value.code == "DOCUMENT_MISSING"


def test_a_corrupt_pdf_is_refused_not_faked(tmp_path: Path) -> None:
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"%PDF-1.4 truncated")
    with pytest.raises(CropError) as refused:
        page_crop(_anchor(), _source(broken), tmp_path / "cache")
    assert refused.value.code == "PDF_UNREADABLE"
    assert not (tmp_path / "cache").exists()
