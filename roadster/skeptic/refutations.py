"""Seven refutation tests.

Each test tries to explain a candidate away. ``refuted=False`` means no explanation was
found and the candidate survives. ``applicable=False`` means the test had nothing to compare.
``reclassify=True`` marks an explanation that makes the difference legitimate; otherwise a
refutation only downgrades the finding to INCONCLUSIVE.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from contracts.models import (
    Basis,
    Candidate,
    Claim,
    Provenance,
    Provision,
    RefutationOutcome,
    RefutationTest,
)

from roadster.ledger.stations import STATION_MISMATCH
from roadster.ledger.units import comparable_quantities, unit_key
from roadster.skeptic.comparison import comparison_for
from roadster.skeptic.reads import ReadEvidence, ReadIndex

CENT = Decimal("0.01")
NON_COMPLIANT_CODES = frozenset({"BELOW_THRESHOLD", "NON_COMPLIANT"})


@dataclass(frozen=True)
class SkepticContext:
    provisions: tuple[Provision, ...] = ()
    bid_date: date | None = None
    provenance: dict[str, Provenance] = field(default_factory=dict)
    read_evidence: ReadEvidence | None = None


@dataclass(frozen=True)
class Check:
    test: RefutationTest
    applicable: bool
    refuted: bool
    reclassify: bool
    note: str

    @property
    def outcome(self) -> RefutationOutcome:
        if not self.applicable:
            return RefutationOutcome.NOT_APPLICABLE
        if not self.refuted:
            return RefutationOutcome.CLEARED
        return RefutationOutcome.RECLASSIFIED if self.reclassify else RefutationOutcome.DOWNGRADED


CheckFn = Callable[[Candidate, Sequence[Claim], SkepticContext], Check]


def _values(claims: Sequence[Claim]) -> list[tuple[Claim, Decimal]]:
    return [(c, c.value_decimal) for c in claims if c.value_decimal is not None]


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _in_force(provision: Provision, on: date | None) -> bool:
    if on is None:
        return True
    if provision.effective_from is not None and provision.effective_from > on:
        return False
    return provision.effective_to is None or provision.effective_to >= on


def check_basis(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    if candidate.reason_code == STATION_MISMATCH:
        return Check(RefutationTest.BASIS, True, False, False, "declared station equation relates both bases")
    applicable = len(claims) >= 2
    known = {c.basis for c in claims if c.basis is not Basis.UNKNOWN}
    refuted = applicable and len(known) > 1
    note = "bases differ: " + ", ".join(sorted(b.value for b in known))
    return Check(RefutationTest.BASIS, applicable, refuted, True, note if refuted else "one basis")


def check_revision(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    applicable = len(claims) >= 2
    revisions = {c.anchor.revision for c in claims}
    refuted = applicable and len(revisions) > 1
    note = "claims cite different revisions" if refuted else "one revision"
    return Check(RefutationTest.REVISION, applicable, refuted, False, note)


# Computed relations compare attributes by design (quantity vs rate, limits vs length), so a
# difference of attribute names is not a difference of definition. BOQ-QTY-LENGTH checks one
# quantity against its own declared length and width, so a width definition cannot explain it.
# NUM-WORDS compares a figure with its words spelling: one quantity written two ways.
RELATION_FAMILIES = frozenset(
    {"ARITH-TOTAL", "CHAIN-LIMIT", "CHAIN-ORDER", "INTERVAL-GAP", "DERIVATION", "ALIGNMENT-LENGTH"}
)
RELATION_RULES = frozenset({"BOQ-QTY-LENGTH", "NUM-WORDS"})


def check_definition(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    relation = (
        candidate.family in RELATION_FAMILIES or candidate.rule_id in RELATION_RULES
        or candidate.reason_code == STATION_MISMATCH
    )
    applicable = len(claims) >= 2 and not relation
    attributes = {c.attribute for c in claims}
    refuted = applicable and len(attributes) > 1
    note = "claims measure different defined quantities" if refuted else "one definition"
    return Check(RefutationTest.DEFINITION, applicable, refuted, True, note)


def check_read(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    reads = ctx.read_evidence
    if reads is None:
        ledger = {claim.id: claim for claim in claims}
        reads = ReadIndex(ledger, ledger).for_claims(claims)
    if reads.unreadable:
        note = "A material source value is unreadable or missing."
    elif reads.disputed:
        note = "Independent reads disagree at a material source location."
    else:
        note = f"Minimum agreeing reads per source value: {reads.minimum}. Major and Critical require at least 2."
    if reads.region_read:
        note += " An independent PDF parser read the cited region."
    return Check(RefutationTest.READ, bool(claims), reads.unreadable or reads.disputed, False, note)


def check_provision(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    applicable = candidate.reason_code in NON_COMPLIANT_CODES
    found = any(
        p.parameter == candidate.family and _in_force(p, ctx.bid_date) for p in ctx.provisions
    )
    refuted = applicable and not found
    note = "no provision in force for this parameter" if refuted else "provision in force"
    return Check(RefutationTest.PROVISION, applicable, refuted, False, note)


def check_subtotal(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    values = _values(claims)
    mixed_units = len({unit_key(c.unit) for c, _ in values if c.unit}) > 1
    applicable = not mixed_units and any(c.derived_from for c in claims) and len(values) >= 2
    refuted = False
    if applicable:
        (first, a), (second, b) = values[0], values[1]
        gap = _quantize(abs(a - b))
        others = [v for c, v in values if c.id not in {first.id, second.id}]
        refuted = any(_quantize(v) == gap for v in others)
    note = (
        "difference equals another line item (subtotal double count)" if refuted else "no subtotal"
    )
    return Check(RefutationTest.SUBTOTAL, applicable, refuted, True, note)


def check_rounding(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> Check:
    comparison = comparison_for(candidate, claims)
    if comparison is not None:
        # A calculated comparison is rounded on the stated and computed values only, in one unit
        # and at the precision of its own path. Operands such as chainages or a quantity are inputs.
        agree = comparison.agrees
        note = (
            f"values agree at {comparison.places} dp (Clause 1.3 round-half-up)"
            if agree
            else "values differ beyond rounding"
        )
        return Check(RefutationTest.ROUNDING, True, agree, True, note)
    if len(claims) == 2 and all(c.unit for c in claims) and unit_key(claims[0].unit) != unit_key(claims[1].unit):
        normalised = comparable_quantities(claims[0], claims[1])
        if normalised is None:
            return Check(RefutationTest.ROUNDING, False, False, True, "no common unit for rounding")
        equal = normalised[0] == normalised[1]
        note = "converted values agree at 2 dp" if equal else "converted values differ at 2 dp"
        return Check(RefutationTest.ROUNDING, True, equal, True, note)
    values = [_quantize(v) for _, v in _values(claims)]
    applicable = len(values) >= 2
    refuted = applicable and max(values) - min(values) <= CENT
    note = (
        "values agree at 2 dp (Clause 1.3 round-half-up)"
        if refuted
        else "values differ beyond rounding"
    )
    return Check(RefutationTest.ROUNDING, applicable, refuted, True, note)


ALL_CHECKS: tuple[CheckFn, ...] = (
    check_basis,
    check_revision,
    check_definition,
    check_read,
    check_provision,
    check_subtotal,
    check_rounding,
)


def run_checks(candidate: Candidate, claims: Sequence[Claim], ctx: SkepticContext) -> list[Check]:
    return [check(candidate, claims, ctx) for check in ALL_CHECKS]
