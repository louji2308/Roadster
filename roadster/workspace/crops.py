"""Evidence crops: the cited page region, rendered from the document's own file at 150 dpi.

A run writes ``documents.json`` beside its findings: the document ids the pipeline cited, the
package file behind each one and its digest. A crop reads only that file, renders the cited page
with pypdfium2, and keeps the PNG under the run's ``crops/`` folder keyed by the digest, page,
region and render settings. A page that cannot be rendered is refused with the reason, never
replaced by a picture.
"""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from contracts.models import Anchor, PdfLocation, SheetLocation
from PIL import ImageDraw

DOCUMENTS_FILE = "documents.json"
CROPS_DIR = "crops"
DPI = 150
PAD_POINTS = 6.0
RENDER_VERSION = "pdfium-150dpi-v1"
HIGHLIGHT = (214, 40, 40)


class CropError(Exception):
    """A crop that cannot be rendered, with a stable code and the reason for the officer."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class SourceDocument:
    doc_id: str
    path: Path
    sha256: str


def write_documents(out: Path, documents: list[SourceDocument], relative: dict[str, str]) -> None:
    """Record the cited documents of one run; ``relative`` maps doc id to its package path."""
    records = [
        {"id": item.doc_id, "path": relative[item.doc_id], "sha256": item.sha256}
        for item in documents
    ]
    (out / DOCUMENTS_FILE).write_text(
        json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def load_documents(run: Path, package: Path) -> dict[str, SourceDocument]:
    """The documents of a finished run, resolved inside its package folder; empty when unreadable."""
    try:
        payload = json.loads((run / DOCUMENTS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(payload, list):
        return {}
    found: dict[str, SourceDocument] = {}
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        doc_id, relative, digest = entry.get("id"), entry.get("path"), entry.get("sha256")
        if isinstance(doc_id, str) and isinstance(relative, str) and isinstance(digest, str):
            found[doc_id] = SourceDocument(doc_id, package / relative, digest)
    return found


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def page_crop(anchor: Anchor, document: SourceDocument | None, cache: Path) -> bytes:
    """Return the PNG of the cited region, from cache when rendered before."""
    location = anchor.location
    if not isinstance(location, PdfLocation):
        assert isinstance(location, SheetLocation)
        raise CropError(
            "NOT_A_PAGE",
            f"the cited value is a workbook cell ({location.sheet} {location.cell}); "
            "a page crop does not apply to it",
        )
    if document is None:
        raise CropError("DOCUMENT_MISSING", "the cited document is not in this run's package")
    if document.path.suffix.lower() != ".pdf":
        raise CropError("NOT_A_PAGE", "the cited document is not a PDF; only PDF pages are cropped")
    if not document.path.is_file():
        raise CropError("DOCUMENT_MISSING", "the cited document is missing from the package")
    key = hashlib.sha256(
        "|".join(
            [
                RENDER_VERSION,
                document.sha256,
                str(location.page),
                ",".join(repr(float(value)) for value in location.bbox),
            ]
        ).encode("utf-8")
    ).hexdigest()
    cached = cache / f"{key}.png"
    if cached.is_file():
        return cached.read_bytes()
    png = _render(document.path, location)
    cache.mkdir(parents=True, exist_ok=True)
    temporary = cache / f".{key}.tmp"
    temporary.write_bytes(png)
    temporary.replace(cached)
    return png


def _render(path: Path, location: PdfLocation) -> bytes:
    try:
        pdf = pdfium.PdfDocument(str(path))
    except Exception as exc:
        raise CropError("PDF_UNREADABLE", "the cited PDF could not be opened") from exc
    try:
        if location.page > len(pdf):
            raise CropError(
                "PAGE_NOT_IN_DOCUMENT",
                f"page {location.page} is not in the cited PDF, which has {len(pdf)} page(s)",
            )
        page = pdf[location.page - 1]
        try:
            width, height = page.get_size()
            x0, y0, x1, y1 = (float(value) for value in location.bbox)
            if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
                raise CropError(
                    "BBOX_OUTSIDE_PAGE",
                    f"the cited region on page {location.page} has no area on the page",
                )
            scale = DPI / 72.0
            image = page.render(scale=scale).to_pil().convert("RGB")
        except CropError:
            raise
        except Exception as exc:
            raise CropError("PDF_UNREADABLE", "the cited page could not be rendered") from exc
        finally:
            page.close()
    finally:
        pdf.close()
    left = max(0.0, x0 - PAD_POINTS) * scale
    top = max(0.0, y0 - PAD_POINTS) * scale
    right = min(width, x1 + PAD_POINTS) * scale
    bottom = min(height, y1 + PAD_POINTS) * scale
    crop = image.crop((round(left), round(top), round(right), round(bottom)))
    draw = ImageDraw.Draw(crop)
    draw.rectangle(
        (
            round((x0 * scale) - left) - 1,
            round((y0 * scale) - top) - 1,
            round((x1 * scale) - left) + 1,
            round((y1 * scale) - top) + 1,
        ),
        outline=HIGHLIGHT,
        width=2,
    )
    output = io.BytesIO()
    crop.save(output, format="PNG")
    return output.getvalue()
