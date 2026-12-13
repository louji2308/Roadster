"""Read explicit printed references, caption labels and drawing title blocks."""

from __future__ import annotations

import re
from collections.abc import Iterable
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, PdfLocation

from roadster.extract.pdf import Page
from roadster.extract.prose import line_anchor, printed_lines
from roadster.extract.title_block import extract_title_block
from roadster.ledger.references import LABEL, TARGET_ATTRIBUTES, is_identifier, reference_key

ENTITY_TYPE = "DRAWING"
EXTRACTOR = "title-block"
_CITATION = re.compile(
    rf"\b(?:see|refer\s+to|shown\s+in|listed\s+in)\s+(?:the\s+)?{LABEL}\b", re.IGNORECASE
)
_CAPTION = re.compile(rf"^{LABEL}(?=\s*[:\u2013\u2014]|\s+-\s+|\s*$)", re.IGNORECASE)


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
    """Read positioned references and captions on every available page."""

    ordered = list(pages)
    if not ordered:
        return []
    fields = extract_title_block(_page_text(ordered[0]))
    number = fields.get("drawing_number")
    out: list[Claim] = []
    for page in ordered:
        for line in printed_lines(page.words):
            caption = _CAPTION.match(line.text)
            hits = list(_CITATION.finditer(line.text))
            if caption is not None:
                hits.insert(0, caption)
            for match in hits:
                kind = match["kind"].casefold()
                if not is_identifier(kind, match["number"]):
                    continue
                key = reference_key(kind, match["number"])
                anchor = line_anchor(doc_id, revision, page.number, line, match)
                attribute = TARGET_ATTRIBUTES[kind] if match is caption else "cross_reference"
                drawing = attribute == "drawing_number"
                identifier = sha256(
                    repr((doc_id, revision, anchor.location, attribute, key)).encode("utf-8")
                ).hexdigest()
                out.append(
                    Claim(
                        id=identifier, entity_type=ENTITY_TYPE if drawing else "document_reference",
                        entity_key=match["number"] if drawing else key, attribute=attribute,
                        literal=match["number"] if drawing else match[0],
                        value_text=match["number"] if drawing else key,
                        basis=Basis.UNKNOWN, anchor=anchor,
                    )
                )
    if number and not any(
        item.attribute == "drawing_number" and item.value_text == number for item in out
    ):
        out.insert(0, _drawing_claim(doc_id, revision, ordered[0].number, number))
    return out
