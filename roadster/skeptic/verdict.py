"""Verdict and severity assignment. Code decides; no model is consulted here."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from contracts.models import Candidate, Claim, Provenance, Severity, Verdict

from roadster.ledger.confidence import EXACT_TEXT, TEXT_WITHOUT_POSITION
from roadster.skeptic.policy import RulePolicy, SeverityPolicy
from roadster.skeptic.refutations import NON_COMPLIANT_CODES, Check

AUTHORITY_CODE = "AUTHORITY_CONFLICT"
NON_DECIDING = frozenset({Verdict.INCONCLUSIVE, Verdict.LEGITIMATE_DIFFERENCE, Verdict.VERIFIED})


def assign_verdict(candidate: Candidate, checks: Sequence[Check], *, complete: bool) -> Verdict:
    if not complete:
        return Verdict.INCONCLUSIVE
    if any(c.refuted and not c.reclassify for c in checks):
        return Verdict.INCONCLUSIVE
    if any(c.refuted for c in checks):
        return Verdict.LEGITIMATE_DIFFERENCE
    if candidate.reason_code == AUTHORITY_CODE:
        return Verdict.AUTHORITY_CONFLICT
    if candidate.reason_code in NON_COMPLIANT_CODES:
        return Verdict.NON_COMPLIANT
    return Verdict.CONFLICT


def confidence_level(
    raw: float, reads: int, checks: Sequence[Check]
) -> Literal["HIGH", "MEDIUM", "LOW"]:
    """Categorical confidence of a Finding: HIGH, MEDIUM or LOW. It is a level, not a probability.

    ``raw`` is the measured anchor score (EXACT_TEXT or TEXT_WITHOUT_POSITION), ``reads`` the
    agreeing reads, and ``checks`` the refutation outcomes. No model is consulted.
    """
    refuted = any(c.refuted for c in checks)
    if raw >= EXACT_TEXT and reads >= 2 and not refuted:
        return "HIGH"
    if raw >= TEXT_WITHOUT_POSITION and not refuted:
        return "MEDIUM"
    return "LOW"


def agreeing_reads(claims: Sequence[Claim]) -> int:
    tally: dict[tuple[str, str, str], set[tuple[str, str]]] = {}
    for claim in claims:
        if claim.value_decimal is None:
            continue
        value = claim.value_decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        key = (claim.entity_key, claim.attribute, str(value))
        tally.setdefault(key, set()).add((claim.anchor.doc_id, claim.anchor.extractor))
    return max((len(reads) for reads in tally.values()), default=0)


def _provenance_cap(
    provenance: Provenance | None, policy: SeverityPolicy, rule: RulePolicy | None
) -> Severity:
    if provenance is None:
        if rule is None:
            return policy.default_max_without_provenance
        return rule.max_without_provenance
    if provenance is Provenance.C:
        return Severity.ADVISORY
    return policy.order[0]


def critical_allowed(
    checks: Sequence[Check], provenance: Provenance | None, reads: int, policy: SeverityPolicy
) -> bool:
    return (
        provenance is not None
        and provenance in policy.critical_provenance
        and reads >= policy.critical_min_reads
        and not any(c.refuted for c in checks)
    )


def assign_severity(
    candidate: Candidate,
    verdict: Verdict,
    checks: Sequence[Check],
    provenance: Provenance | None,
    reads: int,
    policy: SeverityPolicy,
) -> Severity:
    if verdict in NON_DECIDING:
        return Severity.ADVISORY
    # Keyed on the descriptive rule ID in family; rule_id may name a rule card instead.
    rule = policy.rules.get(candidate.family)
    base = rule.base_severity if rule is not None else policy.default_max_without_provenance
    cap = _provenance_cap(provenance, policy, rule)
    severity = policy.order[max(policy.rank(base), policy.rank(cap))]
    if severity is Severity.CRITICAL and not critical_allowed(checks, provenance, reads, policy):
        severity = Severity.MAJOR
    # U-2-02 (D-52): a finding whose rule is MAJOR and whose value has only one
    # independent read is downgraded to MINOR, because MAJOR needs two agreeing reads.
    # A rule whose base is CRITICAL is already handled above (CRITICAL -> MAJOR).
    rule = policy.rules.get(candidate.family)
    base = rule.base_severity if rule is not None else policy.default_max_without_provenance
    if (
        severity is Severity.MAJOR
        and base is Severity.MAJOR
        and reads < policy.critical_min_reads
        and provenance is not None
        and provenance in policy.critical_provenance
    ):
        severity = Severity.MINOR
    return severity
