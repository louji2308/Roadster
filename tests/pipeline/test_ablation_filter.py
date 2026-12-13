"""Ablation (P10-10): a disabled family is removed and counted; nothing else changes. Built in code."""

from __future__ import annotations

from contracts.models import Candidate, Mode
from roadster.pipeline.run import apply_disabled_families


def _candidate(rule: str, family: str) -> Candidate:
    return Candidate(
        rule_id=rule, family=family, claim_ids=["a", "b"], reason_code="X", mode=Mode.REAL
    )


def test_disabled_family_is_removed_and_counted() -> None:
    items = [_candidate("R1", "ARITH"), _candidate("R2", "CHAINAGE"), _candidate("R3", "ARITH")]
    kept, removed = apply_disabled_families(items, {"ARITH"})
    assert removed == 2
    assert [c.rule_id for c in kept] == ["R2"]


def test_no_disabled_family_keeps_every_candidate() -> None:
    items = [_candidate("R1", "ARITH")]
    kept, removed = apply_disabled_families(items, set())
    assert removed == 0
    assert kept == items


def test_an_unknown_family_removes_nothing() -> None:
    items = [_candidate("R1", "ARITH")]
    kept, removed = apply_disabled_families(items, {"NOT-A-FAMILY"})
    assert removed == 0 and len(kept) == 1
