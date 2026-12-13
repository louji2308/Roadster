"""The calculation behind a derived-length or BOQ line-amount candidate.

Code decides: every figure here is ``Decimal`` arithmetic with round-half-up, and every operand
is a claim copied from a source. The skeptic words a finding from a ``Comparison`` and runs its
rounding check on the stated and computed values. The export rebuilds the same comparison from
the claims a finding cites, so the finding, the PDF and the workbook show one calculation.

Three paths, each at its own precision:

* the three-decimal derivation: stated length against ``(end - start) / 1000`` km, from the two
  endpoint claims;
* the two-decimal arithmetic path: stated length against the length of the declared span claim;
* the BOQ line amount: stated amount against ``quantity x rate`` at two decimals.

Anything that cannot be read as one of these returns ``None``; the caller then abstains.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from contracts.models import Candidate, Claim

from roadster.ledger.chainage import Span, read_span
from roadster.ledger.units import unit_key

ENDPOINTS_REASON = "LENGTH_DERIVATION_MISMATCH"
LENGTH_FAMILY = "DERIVATION"
LINE_FAMILY = "ARITH-TOTAL"

KILOMETRE_QUANTUM = Decimal("0.001")
CENT = Decimal("0.01")
METRES_PER_KM = Decimal(1000)

TWO_PLACE_STAGE = "clause 1.3 recomputation and comparison at two decimal places"
ENDPOINT_STAGE = (
    "kilometre length recomputed from end minus start chainage and compared at three decimal places"
)

KM_LABELS = frozenset({"", "km", "kilometre", "kilometres", "kilometer", "kilometers"})
METRE_LABELS = frozenset({"", "m", "metre", "metres", "meter", "meters"})
START, END, SPAN, LENGTH = "start_m", "end_m", "chainage_limits", "project_length_km"
AMOUNT, QUANTITY, RATE = "boq_amount", "boq_quantity", "boq_rate"
_PLACES = {2: "two", 3: "three"}


@dataclass(frozen=True)
class Operand:
    """One source claim and the role it plays in the calculation."""

    label: str
    claim: Claim


@dataclass(frozen=True)
class Comparison:
    """A stated value, the value computed from its source operands, and how it was computed."""

    stated: Operand
    supporting: tuple[Operand, ...]
    stated_value: Decimal
    exact_value: Decimal
    computed_value: Decimal
    unit: str | None
    places: int
    stage: str
    stated_noun: str
    computed_noun: str
    expression: str
    computed_note: str

    @property
    def operands(self) -> tuple[Operand, ...]:
        return (self.stated, *self.supporting)

    @property
    def stated_text(self) -> str:
        claim = self.stated.claim
        unit = claim.unit or self.unit
        return f"{claim.literal} {unit}" if unit else claim.literal

    @property
    def computed_text(self) -> str:
        figure = format(self.computed_value, "f")
        return f"{figure} {self.unit}" if self.unit else figure

    @property
    def differs(self) -> bool:
        """True when the stated value is not exactly the computed one, before any rounding."""
        return self.stated_value != self.exact_value

    @property
    def agrees(self) -> bool:
        """True when both values are the same after round-half-up at this path's precision."""
        quantum = Decimal(1).scaleb(-self.places)
        return self.stated_value.quantize(quantum, rounding=ROUND_HALF_UP) == self.computed_value

    @property
    def summary(self) -> str:
        places = _PLACES.get(self.places, str(self.places))
        return (
            f"Calculation: stated {self.stated_noun} {self.stated_text}; "
            f"{self.computed_noun} {self.computed_text} = {self.expression}, "
            f"rounded half up to {places} decimal places."
        )

    @property
    def second_value(self) -> str:
        """The computed side as the second displayed value of the finding wording."""
        return f"{self.computed_text} ({self.computed_note})"


def _show(claim: Claim) -> str:
    return f"{claim.literal} {claim.unit}" if claim.unit else claim.literal


def _number(claim: Claim) -> Decimal | None:
    return None if claim.empty_state is not None else claim.value_decimal


def _metres(claim: Claim) -> Decimal | None:
    if claim.empty_state is not None:
        return None
    if claim.chainage_m is not None:
        return claim.chainage_m
    if claim.value_decimal is not None and unit_key(claim.unit) in METRE_LABELS:
        return claim.value_decimal
    return None


def _stated_length(claim: Claim) -> Decimal | None:
    value = _number(claim)
    return value if value is not None and unit_key(claim.unit) in KM_LABELS else None


def _kilometres(start_m: Decimal, end_m: Decimal, quantum: Decimal) -> tuple[Decimal, Decimal]:
    exact = (end_m - start_m) / METRES_PER_KM
    return exact, exact.quantize(quantum, rounding=ROUND_HALF_UP)


def length_from_endpoints(claims: Sequence[Claim]) -> Comparison | None:
    """Stated length against the two endpoint claims, at three decimal places."""
    ends = {c.attribute: c for c in claims if c.attribute in (START, END)}
    stated = [c for c in claims if c.attribute not in (START, END)]
    if len(claims) != 3 or len(ends) != 2 or len(stated) != 1:
        return None
    start, end, length = ends[START], ends[END], stated[0]
    start_m, end_m, stated_km = _metres(start), _metres(end), _stated_length(length)
    if start_m is None or end_m is None or stated_km is None:
        return None
    exact, computed = _kilometres(start_m, end_m, KILOMETRE_QUANTUM)
    return Comparison(
        stated=Operand("stated length", length),
        supporting=(Operand("end chainage", end), Operand("start chainage", start)),
        stated_value=stated_km,
        exact_value=exact,
        computed_value=computed,
        unit="km",
        places=3,
        stage=ENDPOINT_STAGE,
        stated_noun="length",
        computed_noun="computed length",
        expression=f"(end chainage {_show(end)} - start chainage {_show(start)}) / 1000",
        computed_note="computed from the chainage limits",
    )


def length_from_span(claims: Sequence[Claim]) -> Comparison | None:
    """Stated length against the declared span claim, at two decimal places."""
    spans = [c for c in claims if c.attribute == SPAN]
    stated = [c for c in claims if c.attribute == LENGTH]
    if len(claims) != 2 or len(spans) != 1 or len(stated) != 1:
        return None
    declared, length = spans[0], stated[0]
    stated_km = _stated_length(length)
    span = read_span(declared.value_text) if declared.value_text else None
    if stated_km is None or not isinstance(span, Span):
        return None
    exact, computed = _kilometres(span.start_m, span.end_m, CENT)
    return Comparison(
        stated=Operand("stated length", length),
        supporting=(Operand("declared chainage span", declared),),
        stated_value=stated_km,
        exact_value=exact,
        computed_value=computed,
        unit="km",
        places=2,
        stage=TWO_PLACE_STAGE,
        stated_noun="length",
        computed_noun="computed length",
        expression=(
            f"(end chainage {format(span.end_m, 'f')} m - start chainage "
            f"{format(span.start_m, 'f')} m) / 1000 from the declared span {declared.literal}"
        ),
        computed_note="computed from the declared chainage span",
    )


def line_amount(claims: Sequence[Claim]) -> Comparison | None:
    """Stated BOQ line amount against quantity x rate, at two decimal places."""
    roles = {c.attribute: c for c in claims if c.attribute in (AMOUNT, QUANTITY, RATE)}
    if len(claims) != 3 or len(roles) != 3:
        return None
    amount, quantity, rate = roles[AMOUNT], roles[QUANTITY], roles[RATE]
    stated, count, price = _number(amount), _number(quantity), _number(rate)
    if stated is None or count is None or price is None:
        return None
    exact = count * price
    return Comparison(
        stated=Operand("stated amount", amount),
        supporting=(Operand("quantity", quantity), Operand("rate", rate)),
        stated_value=stated,
        exact_value=exact,
        computed_value=exact.quantize(CENT, rounding=ROUND_HALF_UP),
        unit=amount.unit,
        places=2,
        stage=TWO_PLACE_STAGE,
        stated_noun="amount",
        computed_noun="calculated amount",
        expression=f"quantity {_show(quantity)} x rate {_show(rate)}",
        computed_note="calculated from quantity and rate",
    )


def expects_comparison(candidate: Candidate) -> bool:
    """True when the candidate's reason names a derived length, so it must be shown as a calculation."""
    return candidate.reason_code == ENDPOINTS_REASON or LENGTH_FAMILY in (
        candidate.rule_id,
        candidate.family,
    )


def comparison_for(candidate: Candidate, claims: Sequence[Claim]) -> Comparison | None:
    """The calculation behind a candidate, chosen by its reason; None when it is not one."""
    if candidate.reason_code == ENDPOINTS_REASON:
        return length_from_endpoints(claims)
    names = (candidate.rule_id, candidate.family)
    if LENGTH_FAMILY in names:
        return length_from_span(claims)
    if LINE_FAMILY in names:
        return line_amount(claims)
    return None


def comparison_from_claims(claims: Sequence[Claim]) -> Comparison | None:
    """The calculation the cited claims form, for readers that hold no candidate (the export)."""
    for build in (length_from_endpoints, length_from_span, line_amount):
        found = build(claims)
        if found is not None:
            return found
    return None
