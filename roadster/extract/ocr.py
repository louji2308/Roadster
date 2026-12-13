"""Local OCR for raster/hybrid PDF pages: two independent reads (D-52).

Each page is rendered once and read by two local engines, Tesseract and PaddleOCR. Both run on
this machine; no page image leaves it (the PaddleOCR models are downloaded once, on first use, and
then run offline). A value that feeds a CRITICAL or MAJOR finding needs two agreeing reads, and
the skeptic counts reads by (document, extractor). So each engine's words are kept apart and
labelled with its own engine name. A failed engine is recorded in `errors`, never swallowed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import fitz
import pytesseract
from PIL import Image

from roadster.extract.pdf import Word

PRIMARY_ENGINE = "tesseract-ocr"
SECOND_ENGINE = "paddle-ocr"

_TESSERACT_CANDIDATES = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    "/usr/bin/tesseract",
    "/usr/local/bin/tesseract",
]
_paddle_engine: Any = None


@dataclass(frozen=True)
class OcrReads:
    """Words from each engine for one page, and why an engine produced none."""

    primary: tuple[Word, ...]
    second: tuple[Word, ...]
    errors: tuple[str, ...]


def _tesseract_cmd() -> str:
    for candidate in _TESSERACT_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    return "tesseract"


def _render(path: Path, number: int, dpi: int) -> Image.Image:
    document = fitz.open(str(path))
    try:
        page = document[number - 1]
        pixmap = page.get_pixmap(matrix=fitz.Matrix(dpi / 72.0, dpi / 72.0))
        return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    finally:
        document.close()


def _tesseract_words(image: Image.Image, number: int, dpi: int) -> list[Word]:
    pytesseract.pytesseract.tesseract_cmd = _tesseract_cmd()
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    scale = 72.0 / dpi
    words: list[Word] = []
    for i in range(len(data["text"])):
        text = (data["text"][i] or "").strip()
        if not text:
            continue
        try:
            conf = float(data["conf"][i])
        except (TypeError, ValueError):
            conf = -1.0
        if conf < 0:
            continue
        x = float(data["left"][i]) * scale
        y = float(data["top"][i]) * scale
        w = float(data["width"][i]) * scale
        h = float(data["height"][i]) * scale
        words.append(Word(text=text, page=number, bbox=(x, y, x + w, y + h), size=0.0))
    return words


def _paddle() -> Any:
    """The PaddleOCR engine, created once: its start-up loads the models and takes some seconds."""
    global _paddle_engine
    if _paddle_engine is None:
        os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
        from paddleocr import PaddleOCR

        _paddle_engine = PaddleOCR(use_angle_cls=True, lang="en")
    return _paddle_engine


def _paddle_words(image: Image.Image, number: int, dpi: int) -> list[Word]:
    import numpy as np

    result = _paddle().ocr(np.array(image))
    scale = 72.0 / dpi
    words: list[Word] = []
    if not result:
        return words
    for line in result[0] or []:
        box = line[0]
        text = (line[1][0] or "").strip()
        if not text:
            continue
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        words.append(
            Word(
                text=text,
                page=number,
                bbox=(min(xs) * scale, min(ys) * scale, max(xs) * scale, max(ys) * scale),
                size=0.0,
            )
        )
    return words


def ocr_pdf_page_reads(path: Path, number: int, *, dpi: int = 300) -> OcrReads:
    """Render one page and read it with both engines; each engine's failure is recorded."""
    image = _render(path, number, dpi)
    errors: list[str] = []
    try:
        primary = tuple(_tesseract_words(image, number, dpi))
    except Exception as error:  # recorded, not hidden: the page keeps only the second read
        primary = ()
        errors.append(f"{PRIMARY_ENGINE} failed: {type(error).__name__}")
    try:
        second = tuple(_paddle_words(image, number, dpi))
    except Exception as error:
        second = ()
        errors.append(f"{SECOND_ENGINE} failed: {type(error).__name__}")
    return OcrReads(primary=primary, second=second, errors=tuple(errors))
