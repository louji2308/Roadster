"""Package preflight: one package must hold one project (P3-26, built on P3-11).

A highway package can hold schedules for several roads. Comparing them by chainage then
produces findings about unrelated roads (16 false positives on the public three-road run).
Two named refusals are recorded before any cross-document check:

``PACKAGE_MULTIPLE_PROJECTS``
    the documents state different highway numbers and no number holds a strict majority.
``PACKAGE_DISJOINT_CHAINAGE``
    the documents state chainage limits that do not overlap.

When a refusal is recorded, candidates citing claims from more than one document are dropped:
they are comparisons across projects. Per-document checks still run. A single outlier beside a
strict majority is not a refusal; it is an ``IDENTITY`` candidate for review (P3-11).
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

from contracts.models import Candidate, Claim

from roadster.engines.identity.claims import CODE, ENTITY_TYPE, LENGTH
from roadster.ledger.chainage import ParseProblem, read_span

MULTIPLE_PROJECTS = "PACKAGE_MULTIPLE_PROJECTS"
DISJOINT_CHAINAGE = "PACKAGE_DISJOINT_CHAINAGE"


def _first_per_document(
    claims: list[Claim], attribute: str, entity_type: str | None
) -> dict[str, Claim]:
    by_doc: dict[str, Claim] = {}
    for claim in claims:
        if claim.attribute != attribute:
            continue
        if entity_type is not None and claim.entity_type != entity_type:
            continue
        by_doc.setdefault(claim.anchor.doc_id, claim)
    return by_doc


def document_codes(claims: list[Claim]) -> dict[str, str]:
    return {
        doc_id: claim.value_text
        for doc_id, claim in _first_per_document(claims, CODE, ENTITY_TYPE).items()
        if claim.value_text
    }


def document_spans(claims: list[Claim]) -> dict[str, tuple[Decimal, Decimal]]:
    spans: dict[str, tuple[Decimal, Decimal]] = {}
    for doc_id, claim in _first_per_document(claims, "chainage_limits", None).items():
        raw = claim.value_text or claim.literal
        if not raw:
            continue
        span = read_span(raw)
        if isinstance(span, ParseProblem):
            continue
        spans[doc_id] = (span.start_m, span.end_m)
    return spans


def document_lengths(claims: list[Claim]) -> dict[str, Decimal]:
    return {
        doc_id: claim.value_decimal
        for doc_id, claim in _first_per_document(claims, LENGTH, ENTITY_TYPE).items()
        if claim.value_decimal is not None
    }


def package_refusal(claims: list[Claim]) -> str | None:
    """The refusal reason for this package, or ``None`` when it holds one project."""

    codes = document_codes(claims)
    if len(set(codes.values())) > 1:
        _, votes = Counter(codes.values()).most_common(1)[0]
        if votes * 2 <= len(codes):
            return MULTIPLE_PROJECTS
    spans = document_spans(claims)
    if len(spans) > 1:
        overlap = min(end for _, end in spans.values()) - max(start for start, _ in spans.values())
        if overlap <= 0:
            return DISJOINT_CHAINAGE
    return None


def drop_cross_document(
    candidates: list[Candidate], claims: list[Claim]
) -> tuple[list[Candidate], int]:
    """Drop candidates that compare claims from more than one document; count them."""

    doc_of = {claim.id: claim.anchor.doc_id for claim in claims}
    kept: list[Candidate] = []
    dropped = 0
    for candidate in candidates:
        documents = {doc_of.get(claim_id) for claim_id in candidate.claim_ids}
        documents.discard(None)
        if len(documents) > 1:
            dropped += 1
        else:
            kept.append(candidate)
    return kept, dropped
