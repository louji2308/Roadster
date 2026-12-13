"""Drawing numbers from a drawing's title block (P10-06, GAD title blocks).

Only the drawing number is produced here. The cross-reference engine (XREF-DANGLING) needs the
targets that table captions, section headings and schedule captions would supply; no producer of
those exists yet, so producing `cross_reference` claims now would flag every reference as dangling.
That producer is a logged follow-up, not part of this module.
"""

from __future__ import annotations

from collections.abc import Iterable
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, PdfLocation

from roadster.extract.pdf import Page
from roadster.extract.title_block import extract_title_block

ENTITY_TYPE = "DRAWING"
EXTRACTOR = "title-block"


def _page_text(page: Page) -> str:
    return " ".join(word.text for word in page.words)


def _drawing_claim(doc_id: str, revision: str, page_number: int, number: str) -> Claim:
    claim_id = sha256(
        "\0".join([doc_id, revision, ENTITY_TYPE, "drawing_number", number]).encode("utf-8")
    ).hexdigest()
    return Claim(
        id=claim_id,
        entity_type=ENTITY_TYPE,
        entity_key=number,
        attribute="drawing_number",
        literal=number,
        value_text=number,
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id=doc_id,
            revision=revision,
            location=PdfLocation(page=page_number, bbox=(0.0, 0.0, 0.0, 0.0)),
            extractor=EXTRACTOR,
            confidence=1.0,
        ),
    )


def reference_claims(doc_id: str, revision: str, pages: Iterable[Page]) -> list[Claim]:
    """The drawing number labelled on the first page, when one is printed there."""

    ordered = list(pages)
    if not ordered:
        return []
    fields = extract_title_block(_page_text(ordered[0]))
    number = fields.get("drawing_number")
    if not number:
        return []
    return [_drawing_claim(doc_id, revision, ordered[0].number, number)]
