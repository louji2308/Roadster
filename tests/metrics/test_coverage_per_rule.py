"""Per-rule coverage: one record per rule, built from inline claims, extraction units and findings."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from contracts.models import (
    Anchor,
    Basis,
    Claim,
    CoverageRecord,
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
from roadster.coverage import CODE_LIMIT, RULE_INPUTS, build_coverage, default_specs
from roadster.metrics.certificate import rule_reviewed
from roadster.registry.loader import load_rule_cards
from roadster.skeptic.policy import load_policy

TS = datetime(2026, 12, 1, tzinfo=UTC)


def _claim(claim_id: str, doc_id: str, page: int, attribute: str) -> Claim:
    return Claim(
        id=claim_id,
        entity_type="STRUCTURE",
        entity_key=f"BR-{claim_id}",
        attribute=attribute,
        literal="1",
        value_text="1",
        basis=Basis.EXISTING,
        anchor=Anchor(
            doc_id=doc_id,
            revision="R1",
            location=PdfLocation(page=page, bbox=(0.0, 0.0, 1.0, 1.0)),
            extractor="TEST",
            confidence=1.0,
        ),
    )


def _unit(doc_id: str, ref: int, status: str, claims: int = 0, reason: str | None = None) -> dict[str, Any]:
    return {"doc_id": doc_id, "unit": "page", "ref": ref, "status": status, "claims": claims, "reason": reason}


def _extraction() -> dict[str, Any]:
    return {
        "records": [
            _unit("DOC-A", 1, "read", 2),
            _unit("DOC-A", 2, "abstained", 0, "raster"),
            _unit("DOC-A", 3, "read", 1),
            _unit("DOC-B", 1, "read", 1),
        ],
        "unmapped": [],
    }


def _claims() -> list[Claim]:
    return [
        _claim("C-1", "DOC-A", 1, "structure_count"),
        _claim("C-2", "DOC-B", 1, "structure_count"),
        _claim("C-3", "DOC-A", 3, "cost_in_words"),
    ]


def _rules(**overrides: Any) -> dict[str, dict[str, Any]]:
    coverage = build_coverage(_extraction(), mode="REAL", claims=_claims(), **overrides)
    return {row["rule_id"]: row for row in coverage["rules"]}


def _anchor(doc_id: str) -> Anchor:
    return Anchor(
        doc_id=doc_id,
        revision="R1",
        location=PdfLocation(page=1, bbox=(0.0, 0.0, 1.0, 1.0)),
        extractor="TEST",
        confidence=1.0,
    )


def _finding(finding_id: str, rule_id: str) -> Finding:
    return Finding(
        id=finding_id,
        rule_id=rule_id,
        family=rule_id,
        verdict=Verdict.CONFLICT,
        severity=Severity.MAJOR,
        confidence_level="MEDIUM",
        evidence_pair=(_anchor("DOC-A"), _anchor("DOC-B")),
        values=[FindingValue(claim_id="C-1", literal="1"), FindingValue(claim_id="C-2", literal="2")],
        suggested_action="TEST action",
        refutations=[],
        model_stamp=ModelStamp(rule_version="TEST-R1", engine_version="TEST-E1"),
        observation_text="TEST observation",
        mode=Mode.REAL,
    )


def test_one_record_per_rule_the_engines_can_emit() -> None:
    rules = _rules()
    expected = set(load_policy().rules) | {card.id for card in load_rule_cards()}
    assert set(rules) == expected
    assert len(rules) == len(expected)


def test_every_policy_rule_has_declared_inputs_or_is_the_compliance_rule() -> None:
    assert set(RULE_INPUTS) | {CODE_LIMIT} == set(load_policy().rules)


def test_rule_counts_the_units_of_its_documents_and_names_the_unreadable_page() -> None:
    row = _rules()["COUNT-MISMATCH"]
    assert row["documents"] == ["DOC-A", "DOC-B"]
    assert row["eligible"] == 4
    assert row["checked"] == 3
    assert row["unassessed"] == 1
    assert row["unreadable_pages"] == [2]
    assert row["unassessed_reason"] == "1 unit(s) of its documents could not be read"


def test_rule_only_sees_the_documents_that_carry_its_inputs() -> None:
    row = _rules()["NUM-WORDS"]
    assert row["documents"] == ["DOC-A"]
    assert row["eligible"] == 3
    assert row["checked"] == 2
    assert row["unreadable_pages"] == [2]


def test_rule_with_no_applicable_input_is_not_eligible_and_not_unassessed() -> None:
    row = _rules()["ARITH-TOTAL"]
    assert row == {
        "rule_id": "ARITH-TOTAL",
        "eligible": 0,
        "checked": 0,
        "unassessed": 0,
        "reviewed": 0,
        "unreadable_pages": [],
        "unassessed_reason": None,
        "documents": [],
        "abstained": [],
    }


def test_failed_engine_leaves_its_rule_unchecked_with_the_reason() -> None:
    row = _rules(failed_families=frozenset({"COUNT-MISMATCH"}))["COUNT-MISMATCH"]
    assert row["eligible"] == 4
    assert row["checked"] == 0
    assert row["unassessed"] == 4
    assert "COUNT-MISMATCH engine failed" in str(row["unassessed_reason"])
    assert _rules(failed_families=frozenset({"COUNT-MISMATCH"}))["NUM-WORDS"]["checked"] == 2


def test_rule_card_is_checked_through_its_binding() -> None:
    claims = [_claim("C-4", "DOC-B", 1, "shoulder_width_m")]
    coverage = build_coverage(_extraction(), mode="REAL", claims=claims)
    rows = {row["rule_id"]: row for row in coverage["rules"]}
    assert rows["RC-SHOULDER-WIDTH"]["eligible"] == 1
    assert rows["RC-SHOULDER-WIDTH"]["checked"] == 1
    assert rows["RC-SHOULDER-WIDTH"]["documents"] == ["DOC-B"]
    assert rows[CODE_LIMIT]["documents"] == ["DOC-B"]
    assert rows["RC-GRADIENT-TERRAIN"]["eligible"] == 0


def test_disabled_rule_card_without_binding_matches_nothing() -> None:
    specs = default_specs()
    assert specs["RC-GRADIENT-TERRAIN"].inputs.matches(_claim("C-5", "DOC-A", 1, "anything")) is False


def test_document_level_records_are_kept_under_documents() -> None:
    coverage = build_coverage(_extraction(), mode="REAL", claims=_claims())
    documents = {doc["rule_id"]: doc for doc in coverage["documents"]}
    assert documents["DOC-A"]["eligible"] == 3
    assert documents["DOC-A"]["unreadable_pages"] == [2]
    assert documents["DOC-B"]["eligible"] == 1


def test_certificate_is_not_run_without_an_extraction() -> None:
    coverage = build_coverage(None)
    assert coverage["status"] == "not run"
    assert coverage["rules"] == []


def test_reviewed_counts_the_rule_findings_that_have_a_review() -> None:
    records = [CoverageRecord.model_validate(row) for row in _rules().values()]
    findings = [_finding("F-1", "COUNT-MISMATCH"), _finding("F-2", "COUNT-MISMATCH"), _finding("F-3", "NUM-WORDS")]
    reviews = {
        "F-1": Review(finding_id="F-1", officer="OFFICER-1", status=ReviewStatus.CONFIRMED, ts=TS),
        "F-2": Review(finding_id="F-2", officer="OFFICER-1", status=ReviewStatus.OPEN, ts=TS),
        "F-3": Review(
            finding_id="F-3",
            officer="OFFICER-1",
            status=ReviewStatus.NOT_USEFUL,
            reason_code=NotUsefulReason.DUPLICATE,
            ts=TS,
        ),
    }
    by_rule = {row.rule_id: row for row in rule_reviewed(records, findings, reviews)}
    assert by_rule["COUNT-MISMATCH"].reviewed == 1
    assert by_rule["NUM-WORDS"].reviewed == 1
    assert by_rule["ARITH-TOTAL"].reviewed == 0


@pytest.mark.parametrize("status", [ReviewStatus.RESOLVED, ReviewStatus.FOLLOW_UP])
def test_a_review_that_is_not_counted_still_marks_the_finding_reviewed(status: ReviewStatus) -> None:
    records = [CoverageRecord.model_validate(_rules()["COUNT-MISMATCH"])]
    reviews = {"F-1": Review(finding_id="F-1", officer="OFFICER-1", status=status, ts=TS)}
    rows = rule_reviewed(records, [_finding("F-1", "COUNT-MISMATCH")], reviews)
    assert rows[0].reviewed == 1
