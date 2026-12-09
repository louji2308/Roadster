"""Inline builders for known-answer tests. Every identifier is an obviously fictional placeholder."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from contracts.models import (
    AuthorityLevel,
    Basis,
    Claim,
    EmptyState,
    Mode,
    PdfLocation,
    Provenance,
    Provision,
    RuleCard,
    SheetLocation,
)
from roadster.engines.compliance import ComplianceEngine
from roadster.pipeline.engines import RunContext
from roadster.registry.loader import Binding, LoadedRegistry

from tests.skeptic.factories import anchor, provision

SYN_DOC_A = "SYN-DOC-A"
SYN_DOC_B = "SYN-DOC-B"
SYN_DOC_C = "SYN-DOC-C"
SYN_BOQ = "SYN-DOC-BOQ"
SHOULDER_CARD = "SYN-CARD-SHOULDER"
SHOULDER_PARAM = "SYN-PARAM-SHOULDER"


def claim(
    cid: str,
    attribute: str,
    *,
    number: str | None = None,
    text: str | None = None,
    literal: str | None = None,
    chainage: str | None = None,
    entity: str = "SYN-ENTITY-1",
    entity_type: str = "asset",
    doc: str = SYN_DOC_A,
    basis: Basis = Basis.DESIGN,
    empty_state: EmptyState | None = None,
    location: PdfLocation | SheetLocation | None = None,
) -> Claim:
    where = anchor(doc_id=doc)
    if location is not None:
        where = where.model_copy(update={"location": location})
    if literal is None:
        literal = text if text is not None else (number or "")
    return Claim(
        id=cid,
        entity_type=entity_type,
        entity_key=entity,
        attribute=attribute,
        literal=literal,
        value_decimal=None if number is None else Decimal(number),
        value_text=text,
        chainage_m=None if chainage is None else Decimal(chainage),
        basis=basis,
        anchor=where,
        empty_state=empty_state,
    )


def row_location(top: float, page: int = 1) -> PdfLocation:
    """A table row whose top edge sits at ``top`` on the page (larger means higher)."""
    return PdfLocation(page=page, bbox=(0.0, top - 50.0, 10.0, top))


def ctx(
    *claims: Claim,
    provisions: tuple[Provision, ...] = (),
    document_types: dict[str, str] | None = None,
    bid_date: date | None = None,
) -> RunContext:
    return RunContext(
        claims=tuple(claims),
        provisions=tuple(provisions),
        bid_date=bid_date,
        document_types=dict(document_types or {}),
        mode=Mode.REAL,
    )


def boq_line(
    key: str,
    *,
    code: str,
    unit: str | None = None,
    quantity: str | None = None,
    rate: str | None = None,
    amount: str | None = None,
    length: str | None = None,
    width: str | None = None,
    doc: str = SYN_BOQ,
) -> list[Claim]:
    out = [claim(f"{key}-code", "boq_item_code", text=code, entity=key, entity_type="boq", doc=doc)]
    if unit is not None:
        out.append(
            claim(f"{key}-unit", "boq_unit", text=unit, entity=key, entity_type="boq", doc=doc)
        )
    numbers = (
        ("boq_quantity", quantity),
        ("boq_rate", rate),
        ("boq_amount", amount),
        ("boq_length", length),
        ("boq_width", width),
    )
    for attribute, raw in numbers:
        if raw is not None:
            out.append(
                claim(
                    f"{key}-{attribute}",
                    attribute,
                    number=raw,
                    entity=key,
                    entity_type="boq",
                    doc=doc,
                )
            )
    return out


def shoulder_provision(
    pid: str,
    *,
    threshold: str,
    issue: date = date(2015, 1, 1),
    authority: AuthorityLevel = AuthorityLevel.MORTH_CIRCULAR,
    citation: str = "SYN-STD-SHOULDER clause 1",
) -> Provision:
    return provision(
        parameter=SHOULDER_PARAM, threshold=threshold, provenance=Provenance.A
    ).model_copy(
        update={
            "id": pid,
            "authority": authority,
            "issue_date": issue,
            "edition": str(issue.year),
            "scope": {"section_type": "OPEN_COUNTRY"},
            "citation": citation,
        }
    )


def shoulder_engine(*provisions: Provision) -> ComplianceEngine:
    """Compliance engine over a synthetic one-card registry; the card lists the given provisions."""

    card = RuleCard(
        id=SHOULDER_CARD,
        title="Synthetic shoulder width card",
        parameter=SHOULDER_PARAM,
        provision_ids=[p.id for p in provisions],
        provenance=Provenance.A,
        status="ACTIVE",
    )
    binding = Binding(
        rule_id=SHOULDER_CARD,
        claim_attribute="shoulder_width_m",
        direction="MIN",
        scope={"section_type": "OPEN_COUNTRY"},
    )
    registry = LoadedRegistry(
        provisions=provisions, cards=(card,), bindings={SHOULDER_CARD: binding}
    )
    return ComplianceEngine(mode=Mode.REAL, registry=registry)
