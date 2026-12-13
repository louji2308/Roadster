"""Read a cited native PDF region with a second local parser."""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path

import pymupdf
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
        self.documents: dict[Path, pymupdf.Document | None] = {}

    def __call__(self, claim: Claim) -> bool | None:
        anchor = claim.anchor
        where = anchor.location
        path = self.paths.get((anchor.doc_id, anchor.revision))
        if path is None or not isinstance(where, PdfLocation):
            return None
        box = pymupdf.Rect(where.bbox)
        if box.is_empty or box.is_infinite:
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

    def _text(self, path: Path, number: int, box: pymupdf.Rect) -> str | None:
        if path not in self.documents:
            try:
                self.documents[path] = self.resources.enter_context(pymupdf.open(path))
            except (OSError, RuntimeError, ValueError):
                self.documents[path] = None
        document = self.documents[path]
        if document is None or number > document.page_count:
            return None
        try:
            page = document[number - 1]
            if page.rotation or page.cropbox_position != pymupdf.Point(0, 0):
                return None
            # The two parsers use different font heights. Include the full vertical extent
            # of a nearby word, then retain only words centred inside the source region.
            padding = box.height * 0.35
            clip = pymupdf.Rect(
                box.x0 - box.height, box.y0 - padding, box.x1 + box.height, box.y1 + padding
            )
            words = page.get_text("words", clip=clip, sort=True)
            return " ".join(
                word[4]
                for word in words
                if word[0] >= box.x0 - 0.5
                and word[2] <= box.x1 + 0.5
                and box.y0 <= (word[1] + word[3]) / 2 <= box.y1
            )
        except (OSError, RuntimeError, ValueError):
            return None
