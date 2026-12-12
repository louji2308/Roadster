"""Local OCR for raster/hybrid PDF pages (Tesseract + PyMuPDF rendering)."""

from __future__ import annotations

import os
from pathlib import Path

import fitz
import pytesseract
from PIL import Image

from roadster.extract.pdf import Word

_TESSERACT_CANDIDATES = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    "/usr/bin/tesseract",
    "/usr/local/bin/tesseract",
]


def _tesseract_cmd() -> str:
    for candidate in _TESSERACT_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    return "tesseract"


def ocr_pdf_page(path: Path, number: int, *, dpi: int = 300) -> list[Word]:
    """Render one page of a PDF and OCR it; return Words with page-local bboxes."""
    pytesseract.pytesseract.tesseract_cmd = _tesseract_cmd()
    document = fitz.open(str(path))
    try:
        page = document[number - 1]
        matrix = fitz.Matrix(dpi / 72.0, dpi / 72.0)
        pixmap = page.get_pixmap(matrix=matrix)
        image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    finally:
        document.close()

    scale = 72.0 / dpi
    words: list[Word] = []
    n = len(data["text"])
    for i in range(n):
        text = (data["text"][i] or "").strip()
        if not text:
            continue
        conf = data["conf"][i]
        try:
            conf_val = float(conf)
        except (TypeError, ValueError):
            conf_val = -1.0
        if conf_val < 0:
            continue
        x = float(data["left"][i]) * scale
        y = float(data["top"][i]) * scale
        w = float(data["width"][i]) * scale
        h = float(data["height"][i]) * scale
        words.append(
            Word(text=text, page=number, bbox=(x, y, x + w, y + h), size=0.0)
        )
    return words


def paddle_ocr_pdf_page(path: Path, number: int, *, dpi: int = 300) -> list[Word]:
    """Render one page and OCR it with PaddleOCR (local, no network)."""
    import os
    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

    import fitz
    from paddleocr import PaddleOCR
    from PIL import Image

    ocr = PaddleOCR(use_angle_cls=True, lang="en")
    document = fitz.open(str(path))
    try:
        page = document[number - 1]
        matrix = fitz.Matrix(dpi / 72.0, dpi / 72.0)
        pixmap = page.get_pixmap(matrix=matrix)
        image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
        import numpy as np
        result = ocr.ocr(np.array(image))
    finally:
        document.close()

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
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        words.append(
            Word(text=text, page=number, bbox=(x0 * scale, y0 * scale, x1 * scale, y1 * scale), size=0.0)
        )
    return words


def ocr_pdf_page_auto(path: Path, number: int, *, dpi: int = 300) -> list[Word]:
    import os
    engine = os.environ.get("ROADSTER_OCR_ENGINE", "tesseract").lower()
    if engine == "paddle":
        try:
            return paddle_ocr_pdf_page(path, number, dpi=dpi)
        except Exception:
            pass
    return ocr_pdf_page(path, number, dpi=dpi)
