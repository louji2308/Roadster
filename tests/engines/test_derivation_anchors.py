"""Each derivation claim is anchored to the box of its own token, not the first word of the page."""

from __future__ import annotations

from contracts.models import PdfLocation
from roadster.engines.derivation.claims import claims_from_pages
from roadster.extract.pdf import Page, Word


def _page(tokens: list[str]) -> Page:
    words = tuple(
        Word(text=text, page=1, bbox=(10.0 + 40.0 * i, 20.0, 40.0 + 40.0 * i, 30.0), size=9.0)
        for i, text in enumerate(tokens)
    )
    return Page(number=1, words=words, kind="digital", tables=(), characters=())


def test_each_claim_uses_its_own_token_box() -> None:
    page = _page(
        ["Chainage", "limits", "0+000", "to", "5+000", "Project", "length", "(km)", "4.999"]
    )
    claims = claims_from_pages("doc", "r1", [page])
    boxes = {}
    for claim in claims:
        assert isinstance(claim.anchor.location, PdfLocation)
        boxes[claim.attribute] = tuple(claim.anchor.location.bbox)
    assert boxes["start_m"] == page.words[2].bbox
    assert boxes["end_m"] == page.words[4].bbox
    assert boxes["length_km"] == page.words[8].bbox
    assert len(set(boxes.values())) == 3
