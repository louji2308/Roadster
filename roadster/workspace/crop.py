"""Evidence crops: the cited region of a workspace package page, rendered at 150 dpi.

The page is rasterised with pypdfium2, the cited bounding box (PDF points, top-left origin, as
pdfplumber reports it) is outlined, and a padded crop is returned as PNG. Every failure is a
WorkspaceError with a stated reason, so the officer sees why no image exists instead of a blank.
"""

from __future__ import annotations

import io
from pathlib import Path

import pypdfium2 as pdfium
from PIL import ImageDraw
from roadster.workspace.errors import WorkspaceError

CROP_DPI = 150
POINTS_PER_INCH = 72
PADDING_POINTS = 14.0
HIGHLIGHT = (214, 40, 40)
UNAVAILABLE = "EVIDENCE_PAGE_UNAVAILABLE"


def render_crop(source: Path, page_number: int, bbox: tuple[float, float, float, float]) -> bytes:
    """Return a PNG of the cited region, or raise WorkspaceError saying why it cannot be drawn."""
    if not source.is_file():
        raise WorkspaceError(UNAVAILABLE, "the source document is no longer in the package")
    try:
        document = pdfium.PdfDocument(str(source))
    except Exception as exc:
        raise WorkspaceError(
            UNAVAILABLE, f"the source document cannot be opened ({type(exc).__name__})"
        ) from exc
    try:
        if page_number < 1 or page_number > len(document):
            raise WorkspaceError(
                UNAVAILABLE, f"page {page_number} is outside the document ({len(document)} pages)"
            )
        x0, top, x1, bottom = bbox
        if x1 <= x0 or bottom <= top:
            raise WorkspaceError(UNAVAILABLE, "the cited region on the page is empty")
        scale = CROP_DPI / POINTS_PER_INCH
        try:
            image = document[page_number - 1].render(scale=scale).to_pil()
        except Exception as exc:
            raise WorkspaceError(
                UNAVAILABLE, f"page {page_number} cannot be rasterised ({type(exc).__name__})"
            ) from exc
        ImageDraw.Draw(image).rectangle(
            [x0 * scale, top * scale, x1 * scale, bottom * scale], outline=HIGHLIGHT, width=3
        )
        box = (
            max(0, round((x0 - PADDING_POINTS) * scale)),
            max(0, round((top - PADDING_POINTS) * scale)),
            min(image.width, round((x1 + PADDING_POINTS) * scale)),
            min(image.height, round((bottom + PADDING_POINTS) * scale)),
        )
        buffer = io.BytesIO()
        image.crop(box).save(buffer, format="PNG")
        return buffer.getvalue()
    finally:
        document.close()
