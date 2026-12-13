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
# A single token is a few points wide. The crop shows at least this much of the page around it, so the
# outlined value has legible context and the image fills its card instead of shrinking to a sliver.
MIN_WIDTH_POINTS = 300.0
MIN_HEIGHT_POINTS = 100.0
HIGHLIGHT = (214, 40, 40)
UNAVAILABLE = "EVIDENCE_PAGE_UNAVAILABLE"


def _window(low: float, high: float, minimum: float, limit: float) -> tuple[float, float]:
    """The padded span [low, high] widened to ``minimum`` around its centre, kept inside [0, limit]."""
    low, high = low - PADDING_POINTS, high + PADDING_POINTS
    if high - low < minimum:
        centre = (low + high) / 2
        low, high = centre - minimum / 2, centre + minimum / 2
    if low < 0:
        low, high = 0.0, high - low
    if high > limit:
        low, high = low - (high - limit), limit
    return max(0.0, low), min(limit, high)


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
            raise WorkspaceError(
                UNAVAILABLE,
                f"no region was recorded for this value on page {page_number}, so none can be drawn",
            )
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
        left, right = _window(x0, x1, MIN_WIDTH_POINTS, image.width / scale)
        upper, lower = _window(top, bottom, MIN_HEIGHT_POINTS, image.height / scale)
        box = (round(left * scale), round(upper * scale), round(right * scale), round(lower * scale))
        buffer = io.BytesIO()
        image.crop(box).save(buffer, format="PNG")
        return buffer.getvalue()
    finally:
        document.close()
