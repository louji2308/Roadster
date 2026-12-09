"""Synthetic provisions and claims for registry tests. No sample content."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from contracts.models import (
    Anchor,
    Basis,
    Claim,
    Mode,
    PdfLocation,
    Provenance,
    Provision,
    RuleCard,
)


def provision(
    pid: str,
    *,
    authority: str = "MORTH_CIRCULAR",
    issue: str = "2015-01-01",
    threshold: str = "1.5",
    parameter: str = "paved_shoulder_width",
    scope: dict[str, Any] | None = None,
    effective_from: str | None = None,
    effective_to: str | None = None,
    window: int | None = None,
    citation: str = "synthetic citation",
) -> Provision:
    return Provision.model_validate(
        {
            "id": pid,
            "authority": authority,
            "edition": issue[:4],
            "issue_date": date.fromisoformat(issue),
            "effective_from": date.fromisoformat(effective_from) if effective_from else None,
            "effective_to": date.fromisoformat(effective_to) if effective_to else None,
            "applicability_window_days": window,
            "scope": scope if scope is not None else {"section_type": "OPEN_COUNTRY"},
            "parameter": parameter,
            "threshold": Decimal(threshold),
            "unit": "m",
            "citation": citation,
            "page": None,
            "source_url": "https://example.invalid/synthetic",
            "provenance": "C",
            "tests": [],
        }
    )


def card(cid: str, provision_ids: list[str], status: str = "ADVISORY_ONLY") -> RuleCard:
    return RuleCard(
        id=cid,
        title="synthetic",
        parameter="paved_shoulder_width",
        provision_ids=provision_ids,
        provenance=Provenance.C,
        status=status,  # type: ignore[arg-type]
    )


def claim(cid: str, attribute: str, value: str | None, text: str | None = None) -> Claim:
    anchor = Anchor(
        doc_id="DOC-SYNTH-1",
        revision="r1",
        location=PdfLocation(page=1, bbox=(0.0, 0.0, 10.0, 10.0)),
        extractor="synthetic-test",
        confidence=0.9,
    )
    return Claim(
        id=cid,
        entity_type="section",
        entity_key="SEC-1",
        attribute=attribute,
        literal=value or text or "",
        value_decimal=Decimal(value) if value is not None else None,
        value_text=text,
        unit="m" if value is not None else None,
        basis=Basis.DESIGN,
        anchor=anchor,
    )


@dataclass
class Ctx:
    claims: tuple[Claim, ...]
    provisions: tuple[Provision, ...]
    project_code: str = "SYNTH-PROJECT"
    bid_date: date | None = date(2019, 6, 1)
    extra: dict[str, Any] = field(default_factory=dict)
    mode: Mode = Mode.REAL
