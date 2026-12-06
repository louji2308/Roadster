"""Extract anchored text from locally supplied digital PDFs."""

from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass(frozen=True)
class Word:
    text: str
    page: int
    bbox: tuple[float, float, float, float]


@dataclass(frozen=True)
class Page:
    number: int
    words: tuple[Word, ...]
    kind: str


@dataclass(frozen=True)
class PdfResult:
    pages: tuple[Page, ...]


def extract_pdf(path: Path) -> PdfResult:
    pages = []
    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages, 1):
            words = tuple(
                Word(
                    text=word["text"],
                    page=number,
                    bbox=(word["x0"], word["top"], word["x1"], word["bottom"]),
                )
                for word in page.extract_words()
            )
            kind = "text" if words else "raster" if page.images else "unreadable"
            pages.append(Page(number=number, words=words, kind=kind))
    return PdfResult(pages=tuple(pages))
