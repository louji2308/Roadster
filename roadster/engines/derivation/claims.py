"""Chainage limits and stated project length as C1 claims.

Text is read from PDF pages with two patterns: ``Chainage limits <a> to <b>`` gives
``project_limit`` claims (exact chainages), and ``Project length (km) <x>`` gives a
``stated_length`` claim in km. Only the first match per document and attribute is kept.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, EmptyState, PdfLocation

from roadster.extract.pdf import Page
from roadster.ledger.chainage import ParseProblem, read_chainage
from roadster.ledger.confidence import EXACT_TEXT

LIMIT = "project_limit"
STATED = "stated_length"
_LIMITS = re.compile(r"Chainage limits (\S+) to (\S+)")
_LENGTH = re.compile(r"Project length \(km\) (\d+(?:\.\d+)?)")


def _claim_id(doc_id: str, revision: str, entity_type: str, attribute: str) -> str:
    return sha256("\0".join([doc_id, revision, entity_type, attribute]).encode("utf-8")).hexdigest()


def _anchor(doc_id: str, revision: str, page: Page) -> Anchor:
    bbox = page.words[0].bbox if page.words else (0.0, 0.0, 0.0, 0.0)
    return Anchor(
        doc_id=doc_id,
        revision=revision,
        location=PdfLocation(page=page.number, bbox=bbox),
        extractor="pdfplumber",
        confidence=EXACT_TEXT,
    )


def claims_from_pages(doc_id: str, revision: str, pages: Iterable[Page]) -> list[Claim]:
    claims: list[Claim] = []
    seen: set[str] = set()
    for page in pages:
        text = " ".join(word.text for word in page.words)
        match = _LIMITS.search(text)
        if match and "limit" not in seen:
            seen.add("limit")
            claims.extend(_limit_claims(doc_id, revision, page, match.group(1), match.group(2)))
        length = _LENGTH.search(text)
        if length and "length" not in seen:
            seen.add("length")
            claims.append(_length_claim(doc_id, revision, page, length.group(1)))
    return claims


def _limit_claims(doc_id: str, revision: str, page: Page, start: str, end: str) -> list[Claim]:
    out: list[Claim] = []
    for attribute, raw in (("start_m", start), ("end_m", end)):
        parsed = read_chainage(raw)
        claim_id = _claim_id(doc_id, revision, LIMIT, attribute)
        anchor = _anchor(doc_id, revision, page)
        if isinstance(parsed, ParseProblem):
            out.append(
                Claim(
                    id=claim_id,
                    entity_type=LIMIT,
                    entity_key="chainage_limits",
                    attribute=attribute,
                    literal=raw,
                    basis=Basis.DESIGN,
                    anchor=anchor,
                    empty_state=EmptyState.UNREADABLE,
                )
            )
        else:
            out.append(
                Claim(
                    id=claim_id,
                    entity_type=LIMIT,
                    entity_key="chainage_limits",
                    attribute=attribute,
                    literal=str(parsed.metres),
                    value_decimal=parsed.metres,
                    chainage_m=parsed.metres,
                    unit="m",
                    basis=Basis.DESIGN,
                    anchor=anchor,
                )
            )
    return out


def _length_claim(doc_id: str, revision: str, page: Page, raw: str) -> Claim:
    try:
        number = Decimal(raw)
    except InvalidOperation as exc:  # pragma: no cover - the pattern admits only digits
        raise ValueError("stated length must be a decimal") from exc
    return Claim(
        id=_claim_id(doc_id, revision, STATED, "length_km"),
        entity_type=STATED,
        entity_key="project_length_km",
        attribute="length_km",
        literal=raw,
        value_decimal=number,
        unit="km",
        basis=Basis.UNKNOWN,
        anchor=_anchor(doc_id, revision, page),
    )
