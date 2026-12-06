"""Synthetic builders for skeptic tests. No sample content: all identifiers are SYN-*."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from contracts.models import (
    Anchor,
    AuthorityLevel,
    Basis,
    Candidate,
    Claim,
    EmptyState,
    Mode,
    PdfLocation,
    Provenance,
    Provision,
)


def anchor(
    doc_id: str = "SYN-DOC-A",
    revision: str = "SYN-REV-1",
    extractor: str = "ext-a",
    confidence: float = 1.0,
) -> Anchor:
    return Anchor(
        doc_id=doc_id,
        revision=revision,
        location=PdfLocation(page=1, bbox=(0.0, 0.0, 10.0, 10.0)),
        extractor=extractor,
        confidence=confidence,
    )


def claim(
    claim_id: str,
    value: str | None,
    *,
    entity: str = "SYN-CH-001",
    attribute: str = "width",
    unit: str | None = "m",
    basis: Basis = Basis.EXISTING,
    doc_id: str = "SYN-DOC-A",
    revision: str = "SYN-REV-1",
    extractor: str = "ext-a",
    derived_from: tuple[str, ...] = (),
    empty_state: EmptyState | None = None,
    confidence: float = 1.0,
) -> Claim:
    return Claim(
        id=claim_id,
        entity_type="asset",
        entity_key=entity,
        attribute=attribute,
        literal="" if value is None else value,
        value_decimal=None if value is None else Decimal(value),
        unit=unit,
        basis=basis,
        anchor=anchor(doc_id, revision, extractor, confidence),
        derived_from=list(derived_from),
        empty_state=empty_state,
    )


def candidate(
    *claim_ids: str,
    reason: str = "COUNT_MISMATCH",
    family: str = "SYN-FAMILY-W",
    rule: str = "SYN-RULE-W",
) -> Candidate:
    return Candidate(
        rule_id=rule,
        family=family,
        claim_ids=list(claim_ids),
        reason_code=reason,
        mode=Mode.SYNTHETIC,
    )


def provision(
    *,
    parameter: str = "SYN-FAMILY-W",
    threshold: str = "12.00",
    effective_from: date | None = None,
    effective_to: date | None = None,
    provenance: Provenance = Provenance.A,
) -> Provision:
    return Provision(
        id="SYN-PROV-1",
        authority=AuthorityLevel.PROJECT_SCHEDULE,
        edition="SYN-2026",
        issue_date=date(2026, 1, 1),
        effective_from=effective_from,
        effective_to=effective_to,
        scope={},
        parameter=parameter,
        threshold=Decimal(threshold),
        unit="m",
        citation="SYN clause 1",
        provenance=provenance,
    )
