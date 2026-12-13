"""Inline findings for export tests: the real engine runs on synthetic SYN-* claims. No sample content."""

from __future__ import annotations

from decimal import Decimal

from contracts.models import Basis, Claim, Finding, PdfLocation
from roadster.engines.arithmetic import engine as arithmetic
from roadster.engines.derivation import engine as derivation
from roadster.skeptic import SkepticContext, load_policy, run

from tests.known_answers.builders import boq_line, ctx
from tests.skeptic.factories import anchor, candidate, claim, provision


def findings() -> list[Finding]:
    claims = [
        claim("a", "10.00", entity="SYN-CH-001", doc_id="SYN-DOC-A", extractor="ext-a"),
        claim("b", "12.00", entity="SYN-CH-001", doc_id="SYN-DOC-B", extractor="ext-b"),
        claim("c", "10.50", entity="SYN-CH-002", doc_id="SYN-DOC-A", extractor="ext-a"),
        claim("d", "11.00", entity="SYN-CH-002", doc_id="SYN-DOC-B", extractor="ext-b"),
    ]
    ctx = SkepticContext(provisions=(provision(threshold="12.00"),))
    candidates = [
        candidate("a", "b", family="SYN-FAMILY-X", rule="SYN-RULE-X"),
        candidate("c", "d", reason="BELOW_THRESHOLD"),
    ]
    return run(candidates, claims, ctx=ctx, policy=load_policy())


def _on_page(source: Claim, page: int) -> Claim:
    """The claim moved to a page of its own, so every operand has a distinct locator."""
    where = source.anchor.model_copy(
        update={"location": PdfLocation(page=page, bbox=(0.0, 0.0, 10.0, 10.0))}
    )
    return source.model_copy(update={"anchor": where})


def _located(
    claim_id: str,
    attribute: str,
    number: str,
    entity_type: str,
    unit: str,
    page: int,
    chainage: str | None = None,
) -> Claim:
    where = anchor(doc_id="SYN-DOC-A").model_copy(
        update={"location": PdfLocation(page=page, bbox=(0.0, 0.0, 10.0, 10.0))}
    )
    return Claim(
        id=claim_id,
        entity_type=entity_type,
        entity_key="SYN-LIMITS" if entity_type == "project_limit" else "SYN-LENGTH",
        attribute=attribute,
        literal=number,
        value_decimal=Decimal(number),
        chainage_m=None if chainage is None else Decimal(chainage),
        unit=unit,
        basis=Basis.UNKNOWN if entity_type == "stated_length" else Basis.DESIGN,
        anchor=where,
    )


def calculated() -> tuple[list[Finding], list[Claim]]:
    """A derived-length finding (4.999 km stated, 0 m to 5000 m) and a BOQ line-amount finding
    (quantity 2, rate 5, amount 12), raised by the real engines, with the claims they cite."""
    length = [
        _located("LIM-START", "start_m", "0", "project_limit", "m", 2, chainage="0"),
        _located("LIM-END", "end_m", "5000", "project_limit", "m", 3, chainage="5000"),
        _located("LEN-KM", "length_km", "4.999", "stated_length", "km", 1),
    ]
    pages = {"boq_amount": 4, "boq_quantity": 5, "boq_rate": 6}
    line = [
        _on_page(item, pages[item.attribute]) if item.attribute in pages else item
        for item in boq_line("ROW-1", code="ITEM-1", quantity="2", rate="5", amount="12")
    ]
    claims = [*length, *line]
    candidates = [*derivation.run(ctx(*length)), *arithmetic.run(ctx(*line))]
    return run(candidates, claims, policy=load_policy()), claims
