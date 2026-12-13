"""Read a cited native PDF region with a second local parser."""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path

import pypdfium2 as pdfium
from contracts.models import Claim, PdfLocation

from roadster.ledger.chainage import ChainageError, parse_chainage
from roadster.ledger.numbers import read_decimal


def _token_value(claim: Claim, text: str) -> Decimal | str | None:
    if claim.chainage_m is not None:
        try:
            return parse_chainage(text).metres
        except ChainageError:
            return None
    if claim.value_decimal is not None:
        value = read_decimal(text)
        return value if isinstance(value, Decimal) else None
    return " ".join(text.casefold().split()) or None


class PdfRegionReader:
    def __init__(self, paths: Mapping[tuple[str, str], Path], resources: ExitStack) -> None:
        self.paths = paths
        self.resources = resources
        self.documents: dict[Path, pdfium.PdfDocument | None] = {}

    def __call__(self, claim: Claim) -> bool | None:
        anchor = claim.anchor
        where = anchor.location
        path = self.paths.get((anchor.doc_id, anchor.revision))
        if path is None or not isinstance(where, PdfLocation):
            return None
        box = _Box(*where.bbox)
        if box.empty:
            return None
        expected: Decimal | str | None = claim.chainage_m if claim.chainage_m is not None else claim.value_decimal
        if expected is None:
            expected = " ".join((claim.value_text or "").casefold().split())
        # A location that only refers to part of a value (or to an entire unidentified line)
        # cannot establish a second read of the claimed value.
        original = _token_value(claim, claim.literal)
        if original is None or original != expected:
            return None
        observed = self._text(path, where.page, box)
        if not observed:
            return None
        normal = " ".join(observed.casefold().split())
        if normal == " ".join(claim.literal.casefold().split()):
            return True
        # Alternate numeric formatting or extra surrounding text does not certify the value.
        # A different readable number in the same region is a disagreement.
        alternate = _token_value(claim, observed)
        if isinstance(original, Decimal) and isinstance(alternate, Decimal) and original != alternate:
            return False
        if isinstance(original, str) and len(original.split()) == len(normal.split()) == 1:
            return False
        return None

    def _text(self, path: Path, number: int, box: _Box) -> str | None:
        if path not in self.documents:
            try:
                document = pdfium.PdfDocument(str(path))
                self.resources.callback(document.close)
                self.documents[path] = document
            except (OSError, RuntimeError, ValueError, pdfium.PdfiumError):
                self.documents[path] = None
        document = self.documents[path]
        if document is None or number > len(document):
            return None
        try:
            page = document[number - 1]
            left, bottom, _right, _top = page.get_cropbox()
            if page.get_rotation() or left != 0 or bottom != 0:
                return None
            height = page.get_height()
            textpage = page.get_textpage()
            try:
                return _words_in(textpage, height, box)
            finally:
                textpage.close()
        except (OSError, RuntimeError, ValueError, pdfium.PdfiumError):
            return None


class _Box:
    """A region in PDF points with a top-left origin, as stored in the claim."""

    def __init__(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1

    @property
    def empty(self) -> bool:
        return not (self.x1 > self.x0 and self.y1 > self.y0)


def _words_in(textpage: pdfium.PdfTextPage, height: float, box: _Box) -> str:
    """Words whose centre lies inside the region, in reading order.

    PDFium reports character boxes from the bottom-left corner; they are converted to the
    top-left origin used by the claim. A word is a run of non-space characters.
    """
    words: list[str] = []
    current: list[str] = []
    x0 = y0 = float("inf")
    x1 = y1 = float("-inf")

    def flush() -> None:
        if current and x0 >= box.x0 - 0.5 and x1 <= box.x1 + 0.5 and box.y0 <= (y0 + y1) / 2 <= box.y1:
            words.append("".join(current))

    for index in range(textpage.count_chars()):
        char = textpage.get_text_range(index, 1)
        if not char or char.isspace():
            flush()
            current.clear()
            x0 = y0 = float("inf")
            x1 = y1 = float("-inf")
            continue
        left, bottom, right, top = textpage.get_charbox(index)
        current.append(char)
        x0, x1 = min(x0, left), max(x1, right)
        y0, y1 = min(y0, height - top), max(y1, height - bottom)
    flush()
    return " ".join(words)
