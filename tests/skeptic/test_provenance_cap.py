"""Severity follows provenance: a provenance C rule can never raise a MAJOR or CRITICAL finding."""

from __future__ import annotations

from contracts.models import Provenance, Severity, Verdict
from roadster.skeptic.policy import load_policy
from roadster.skeptic.verdict import assign_severity
from tests.skeptic.factories import candidate


def _severity(provenance: Provenance | None) -> Severity:
    return assign_severity(
        candidate("c1", "c2", family="ARITH-TOTAL", rule="RC-TEST"),
        Verdict.CONFLICT,
        [],
        provenance,
        2,
        load_policy(),
    )


def test_provenance_c_is_advisory_only() -> None:
    assert _severity(Provenance.C) in {Severity.ADVISORY, Severity.MINOR}


def test_no_provenance_never_exceeds_major() -> None:
    assert _severity(None) is not Severity.CRITICAL


def test_provenance_a_may_reach_major() -> None:
    assert _severity(Provenance.A) in {Severity.MAJOR, Severity.CRITICAL, Severity.MINOR}