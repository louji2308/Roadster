"""Ground-truth anchors for the synthetic package.

An anchor is the cell a claim was printed in: document, page/bbox or sheet/cell, plus
the value a correct extractor should read there. ``bbox`` is in PDF points with the
origin at the page bottom-left (the convention of the crop tools), ordered
``(x0, y0, x1, y1)``.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal

BBox = tuple[float, float, float, float]

#: Characters outside the standard PDF font encodings that the fixture text uses. They are
#: mapped to ASCII so a printed literal is byte-identical to what a reader extracts.
_ASCII_FALLBACK = {
    "\u2014": "-",  # em dash
    "\u2013": "-",  # en dash
    "\u2212": "-",  # minus sign
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2026": "...",  # ellipsis
    "\u00a0": " ",
}


def ascii_safe(text: str) -> str:
    """Replace typographic punctuation with ASCII so PDF text extraction is exact."""
    if not text:
        return text
    for source, target in _ASCII_FALLBACK.items():
        if source in text:
            text = text.replace(source, target)
    return text


@dataclass(frozen=True)
class AnchorSpec:
    """What a renderer prints in a cell, independent of where it lands."""

    entity_type: str
    entity_key: str
    attribute: str
    literal: str
    value_decimal: Decimal | None = None
    unit: str | None = None
    chainage_m: Decimal | None = None
    basis: str = "DESIGN"
    empty_state: str | None = None


@dataclass(frozen=True)
class Anchor:
    id: str
    doc_id: str
    revision: str
    entity_type: str
    entity_key: str
    attribute: str
    literal: str
    value_decimal: Decimal | None
    unit: str | None
    chainage_m: Decimal | None
    basis: str
    empty_state: str | None
    page: int | None = None
    bbox: BBox | None = None
    sheet: str | None = None
    cell: str | None = None
    extractor: str = "roadster-synth"
    confidence: float = 1.0

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.doc_id, self.entity_key, self.attribute)


def anchor_id(
    doc_id: str, entity_key: str, attribute: str, literal: str, page: int | None, cell: str | None
) -> str:
    """Stable identifier: same statement at the same place -> same id."""
    seed = f"{doc_id}|{entity_key}|{attribute}|{literal}|{page}|{cell}"
    return "anc-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


def make_pdf_anchor(spec: AnchorSpec, doc_id: str, revision: str, page: int, bbox: BBox) -> Anchor:
    literal = ascii_safe(spec.literal)
    return Anchor(
        id=anchor_id(doc_id, spec.entity_key, spec.attribute, literal, page, None),
        doc_id=doc_id,
        revision=revision,
        entity_type=spec.entity_type,
        entity_key=spec.entity_key,
        attribute=spec.attribute,
        literal=literal,
        value_decimal=spec.value_decimal,
        unit=spec.unit,
        chainage_m=spec.chainage_m,
        basis=spec.basis,
        empty_state=spec.empty_state,
        page=page,
        bbox=(round(bbox[0], 2), round(bbox[1], 2), round(bbox[2], 2), round(bbox[3], 2)),
    )


def make_sheet_anchor(
    spec: AnchorSpec, doc_id: str, revision: str, sheet: str, cell: str
) -> Anchor:
    return Anchor(
        id=anchor_id(doc_id, spec.entity_key, spec.attribute, spec.literal, None, cell),
        doc_id=doc_id,
        revision=revision,
        entity_type=spec.entity_type,
        entity_key=spec.entity_key,
        attribute=spec.attribute,
        literal=spec.literal,
        value_decimal=spec.value_decimal,
        unit=spec.unit,
        chainage_m=spec.chainage_m,
        basis=spec.basis,
        empty_state=spec.empty_state,
        sheet=sheet,
        cell=cell,
    )
