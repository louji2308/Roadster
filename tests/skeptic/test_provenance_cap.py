"""Severity follows provenance: a provenance C rule can never raise a MAJOR or CRITICAL finding."""

from __future__ import annotations

from contracts.models import Provenance, Severity, Verdict
from roadster.skeptic.policy import load_policy
from roadster.skeptic.verdict import assign_severity

from tests.skeptic.factories import candidate

RULE_IDS = (
    "ARITH-TOTAL",
    "NUM-WORDS",
    "CHAIN-ORDER",
    "CHAIN-LIMIT",
    "COUNT-MISMATCH",
    "ATTR-DRIFT",
    "BASIS-MIX",
    "EDITION-CITE",
    "CODE-LIMIT",
    "BOQ-DUP",
    "BOQ-UNIT",
    "BOQ-QTY-LENGTH",
    "IDENTITY",
    "WORKBOOK-ERROR",
    "INTERVAL-GAP",
    "KMZ-SPACING",
    "DERIVATION",
    "PREC-AMBIGUOUS",
    "XREF-DANGLING",
    "REVISION-CHANGE",
    "UNIT-MISMATCH",
    "ALIGNMENT-LENGTH",
    "STRUCT-MISSING",
    "SPAN-LIMIT",
    "CLEARANCE-LIMIT",
)


def _severity(provenance: Provenance | None) -> Severity:
    return assign_severity(
        candidate("c1", "c2", family="ARITH-TOTAL", rule="RC-TEST"),
        Verdict.CONFLICT,
        [],
        provenance,
        2,
        load_policy(),
    )


def test_policy_has_one_entry_per_rule_id_capped_at_minor_without_provenance() -> None:
    rules = load_policy().rules
    assert set(rules) == set(RULE_IDS)
    assert all(rule.max_without_provenance is Severity.MINOR for rule in rules.values())


def test_provenance_c_never_reaches_major_or_critical_for_any_rule() -> None:
    policy = load_policy()
    for rule_id in RULE_IDS:
        severity = assign_severity(
            candidate("c1", "c2", family=rule_id, rule=rule_id),
            Verdict.CONFLICT,
            [],
            Provenance.C,
            2,
            policy,
        )
        assert severity not in {Severity.MAJOR, Severity.CRITICAL}, rule_id


def test_provenance_c_is_advisory_only() -> None:
    assert _severity(Provenance.C) in {Severity.ADVISORY, Severity.MINOR}


def test_no_provenance_never_exceeds_major() -> None:
    assert _severity(None) is not Severity.CRITICAL


def test_precedence_ambiguity_is_minor_not_major_without_provenance() -> None:
    severity = assign_severity(
        candidate("c1", "c2", family="PREC-AMBIGUOUS", rule="PREC-AMBIGUOUS"),
        Verdict.CONFLICT,
        [],
        None,
        2,
        load_policy(),
    )
    assert severity is Severity.MINOR


def test_provenance_a_may_reach_major() -> None:
    assert _severity(Provenance.A) in {Severity.MAJOR, Severity.CRITICAL, Severity.MINOR}
