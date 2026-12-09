"""Circuit breaker: a rule whose officer-verified not-useful rate exceeds its tier budget is demoted.

Only CONFIRMED and NOT_USEFUL reviews count, as in precision. A rule's tier is its base severity in
policy/severity.yaml; a rule with no entry uses the policy default. A tier with a null budget is never
demoted. Demotion needs at least `minimum_reviews_before_demotion` counted reviews, and the rate must
be strictly above the budget. The decision is a pure function of the statuses it is given; the API
store chooses those statuses and keeps a demotion until an officer restores the rule.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from contracts.models import ReviewStatus, Severity

from roadster.skeptic.policy import SeverityPolicy

COUNTED_STATUSES = (ReviewStatus.CONFIRMED, ReviewStatus.NOT_USEFUL)
DEMOTED_TO = Severity.ADVISORY


@dataclass(frozen=True)
class BreakerDecision:
    rule_id: str
    tier: Severity
    budget: Decimal | None
    counted: int
    not_useful: int
    demoted: bool
    reason: str

    @property
    def rate(self) -> Fraction | None:
        return None if self.counted == 0 else Fraction(self.not_useful, self.counted)


def decide(rule_id: str, statuses: Iterable[ReviewStatus], policy: SeverityPolicy) -> BreakerDecision:
    counted_statuses = [status for status in statuses if status in COUNTED_STATUSES]
    counted = len(counted_statuses)
    not_useful = sum(1 for status in counted_statuses if status is ReviewStatus.NOT_USEFUL)
    rule = policy.rules.get(rule_id)
    tier = rule.base_severity if rule is not None else policy.default_max_without_provenance
    budget = policy.not_useful_budgets.get(tier)
    minimum = policy.minimum_reviews_before_demotion

    def decision(demoted: bool, reason: str) -> BreakerDecision:
        return BreakerDecision(rule_id, tier, budget, counted, not_useful, demoted, reason)

    if budget is None:
        return decision(False, f"{rule_id}: the {tier.value} tier has no not-useful budget; not demoted")
    if counted < minimum:
        return decision(
            False,
            f"{rule_id}: {counted} counted review(s), below the minimum of {minimum} "
            "before a demotion is decided",
        )
    rate = Fraction(not_useful, counted)
    budget_text = _percent(budget)
    rate_text = _percent(Decimal(rate.numerator) / Decimal(rate.denominator))
    if rate <= Fraction(budget):
        return decision(
            False,
            f"{rule_id}: not-useful rate {rate_text} over {counted} counted reviews is within "
            f"the {tier.value} budget of {budget_text}",
        )
    return decision(
        True,
        f"{rule_id}: not-useful rate {rate_text} over {counted} counted reviews exceeds "
        f"the {tier.value} budget of {budget_text}; demoted to {DEMOTED_TO.value}",
    )


def _percent(fraction: Decimal) -> str:
    value = (fraction * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{value}%"
