"""Circuit breaker: a rule over its not-useful budget is demoted; restore clears the demotion."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path

import pytest
from contracts.models import (
    Anchor,
    Finding,
    FindingValue,
    Mode,
    ModelStamp,
    NotUsefulReason,
    PdfLocation,
    Review,
    ReviewStatus,
    Severity,
    Verdict,
)
from roadster.api.store import Store
from roadster.metrics.breaker import decide
from roadster.skeptic.policy import load_policy

NOT_USEFUL = ReviewStatus.NOT_USEFUL
CONFIRMED = ReviewStatus.CONFIRMED
OLD = datetime(2000, 1, 1, tzinfo=UTC)
RULE_OF = {f"F-{index}": "ARITH-TOTAL" for index in range(1, 9)}
RULE_OF.update({f"G-{index}": "RC-SHOULDER-WIDTH" for index in range(1, 9)})


def test_demotes_a_critical_rule_over_its_budget_with_enough_reviews() -> None:
    decision = decide("ARITH-TOTAL", [NOT_USEFUL] + [CONFIRMED] * 4, load_policy())
    assert decision.demoted is True
    assert decision.tier is Severity.CRITICAL
    assert (decision.counted, decision.not_useful) == (5, 1)
    assert decision.reason == (
        "ARITH-TOTAL: not-useful rate 20.0% over 5 counted reviews exceeds "
        "the CRITICAL budget of 5.0%; demoted to ADVISORY"
    )


def test_no_demotion_below_the_minimum_number_of_reviews() -> None:
    decision = decide("ARITH-TOTAL", [NOT_USEFUL] * 4, load_policy())
    assert decision.demoted is False
    assert "below the minimum of 5" in decision.reason


def test_rate_exactly_at_the_budget_is_not_demoted() -> None:
    decision = decide("NUM-WORDS", [NOT_USEFUL] + [CONFIRMED] * 4, load_policy())
    assert decision.tier is Severity.MINOR
    assert decision.rate == Fraction(1, 5)
    assert decision.demoted is False


def test_major_rule_over_its_budget_is_demoted() -> None:
    decision = decide("CHAIN-ORDER", [NOT_USEFUL] * 2 + [CONFIRMED] * 3, load_policy())
    assert decision.tier is Severity.MAJOR
    assert decision.demoted is True


def test_advisory_tier_has_no_budget_and_is_never_demoted() -> None:
    decision = decide("KMZ-SPACING", [NOT_USEFUL] * 10, load_policy())
    assert decision.budget is None
    assert decision.demoted is False
    assert "has no not-useful budget" in decision.reason


def test_unknown_rule_uses_the_default_tier() -> None:
    policy = load_policy()
    decision = decide("RC-SHOULDER-WIDTH", [NOT_USEFUL] * 2 + [CONFIRMED] * 3, policy)
    assert decision.tier is policy.default_max_without_provenance
    assert decision.demoted is True


def test_only_confirmed_and_not_useful_reviews_are_counted() -> None:
    statuses = [NOT_USEFUL] * 4 + [ReviewStatus.RESOLVED] * 3 + [ReviewStatus.OPEN]
    decision = decide("ARITH-TOTAL", statuses, load_policy())
    assert (decision.counted, decision.not_useful) == (4, 4)
    assert decision.demoted is False


@pytest.fixture
def store_for(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Store:
    monkeypatch.setattr(Store, "_finding_rules", lambda self: RULE_OF)
    monkeypatch.setattr(Store, "finding", lambda self, finding_id: object())
    return Store(data_dir=tmp_path)


def _finding(finding_id: str, rule_id: str, severity: Severity) -> Finding:
    anchor = Anchor(
        doc_id="DOC-A",
        revision="R1",
        location=PdfLocation(page=1, bbox=(0.0, 0.0, 1.0, 1.0)),
        extractor="TEST",
        confidence=1.0,
    )
    return Finding(
        id=finding_id,
        rule_id=rule_id,
        family=rule_id,
        verdict=Verdict.CONFLICT,
        severity=severity,
        confidence_level="MEDIUM",
        evidence_pair=(anchor, anchor),
        values=[FindingValue(claim_id="C-1", literal="1"), FindingValue(claim_id="C-2", literal="2")],
        suggested_action="TEST action",
        refutations=[],
        model_stamp=ModelStamp(rule_version="TEST-R1", engine_version="TEST-E1"),
        observation_text="TEST observation",
        mode=Mode.REAL,
    )


def _review(store: Store, finding_id: str, status: ReviewStatus, ts: datetime) -> None:
    reason = NotUsefulReason.WRONG_VALUE_READ if status is NOT_USEFUL else None
    store.add_review(Review(finding_id=finding_id, officer="OFFICER-1", status=status, reason_code=reason, ts=ts))


def test_demotion_is_stored_with_its_reason_and_served_as_advisory(store_for: Store, tmp_path: Path) -> None:
    for index in range(1, 6):
        _review(store_for, f"F-{index}", NOT_USEFUL, OLD + timedelta(minutes=index))
    state = store_for._rule_state["ARITH-TOTAL"]
    assert state["status"] == "DEMOTED"
    assert str(state["reason"]).startswith("ARITH-TOTAL: not-useful rate 100.0% over 5 counted reviews")
    served = store_for._served(_finding("F-1", "ARITH-TOTAL", Severity.CRITICAL))
    assert served.severity is Severity.ADVISORY
    reloaded = Store(data_dir=tmp_path)
    assert reloaded._rule_state["ARITH-TOTAL"]["status"] == "DEMOTED"


def test_restore_clears_the_demotion_and_counts_reviews_from_then(store_for: Store) -> None:
    for index in range(1, 6):
        _review(store_for, f"F-{index}", NOT_USEFUL, OLD + timedelta(minutes=index))
    assert store_for.restore_rule("ARITH-TOTAL") is True
    state = store_for._rule_state["ARITH-TOTAL"]
    assert state["status"] == "RESTORED"
    assert state["reason"] is None
    served = store_for._served(_finding("F-1", "ARITH-TOTAL", Severity.CRITICAL))
    assert served.severity is Severity.CRITICAL
    _review(store_for, "F-6", NOT_USEFUL, datetime.now(UTC) + timedelta(minutes=1))
    assert store_for._rule_state["ARITH-TOTAL"]["status"] == "RESTORED"


def test_a_card_gets_the_reason_while_demoted_and_loses_it_on_restore(store_for: Store) -> None:
    card = next(rule for rule in store_for.rules if rule.id == "RC-SHOULDER-WIDTH")
    for index in range(1, 6):
        _review(store_for, f"G-{index}", NOT_USEFUL, OLD + timedelta(minutes=index))
    assert card.status == "ADVISORY_ONLY"
    assert card.demotion_reason is not None
    assert store_for.restore_rule("RC-SHOULDER-WIDTH") is True
    assert card.demotion_reason is None


def test_restore_refuses_an_unknown_rule(store_for: Store) -> None:
    assert store_for.restore_rule("NO-SUCH-RULE") is False
