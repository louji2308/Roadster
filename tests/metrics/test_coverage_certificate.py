"""Coverage certificate built from a run's coverage records, with inline extraction and findings."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from contracts.models import (
    Anchor,
    CoverageRecord,
    Finding,
    FindingValue,
    Mode,
    ModelStamp,
    NotUsefulReason,
    Review,
    ReviewStatus,
    Severity,
    SheetLocation,
    Verdict,
)
from roadster.coverage import build_coverage, coverage_records
from roadster.metrics.certificate import coverage_certificate

TS = datetime(2026, 12, 1, tzinfo=UTC)


def _extraction() -> dict[str, Any]:
    return {
        "records": [
            {"doc_id": "DOC-B", "unit": "page", "ref": 2, "status": "abstained", "claims": 0, "reason": "raster"},
            {"doc_id": "DOC-A", "unit": "page", "ref": 3, "status": "read", "claims": 1, "reason": None},
            {"doc_id": "DOC-A", "unit": "page", "ref": 1, "status": "read", "claims": 2, "reason": None},
            {"doc_id": "DOC-A", "unit": "page", "ref": 4, "status": "abstained", "claims": 0, "reason": "unreadable"},
            {"doc_id": "DOC-B", "unit": "page", "ref": 1, "status": "read", "claims": 3, "reason": None},
            {"doc_id": "DOC-C", "unit": "document", "ref": None, "status": "abstained", "claims": 0, "reason": "UNREADABLE"},
        ],
        "unmapped": [],
    }


def _records() -> list[CoverageRecord]:
    coverage = build_coverage(_extraction(), mode="REAL")
    return [CoverageRecord.model_validate(item) for item in coverage_records(coverage)]


def _anchor(doc_id: str) -> Anchor:
    return Anchor(
        doc_id=doc_id,
        revision="R1",
        location=SheetLocation(sheet="S", cell="A1"),
        extractor="TEST",
        confidence=1.0,
    )


def _finding(finding_id: str, doc_a: str, doc_b: str) -> Finding:
    return Finding(
        id=finding_id,
        rule_id="TEST-RULE",
        family="TEST-FAMILY",
        verdict=Verdict.CONFLICT,
        severity=Severity.MINOR,
        confidence_level="MEDIUM",
        evidence_pair=(_anchor(doc_a), _anchor(doc_b)),
        values=[
            FindingValue(claim_id="C-1", literal="1.0"),
            FindingValue(claim_id="C-2", literal="2.0"),
        ],
        suggested_action="TEST action",
        refutations=[],
        model_stamp=ModelStamp(rule_version="TEST-R1", engine_version="TEST-E1"),
        observation_text="TEST observation",
        mode=Mode.REAL,
    )


def _review(finding_id: str, status: ReviewStatus) -> Review:
    reason = NotUsefulReason.DUPLICATE if status is ReviewStatus.NOT_USEFUL else None
    return Review(finding_id=finding_id, officer="OFFICER-1", status=status, reason_code=reason, ts=TS)


def test_certificate_lists_each_rule_with_its_counts() -> None:
    rows = coverage_certificate(_records(), findings=[], reviews={})
    by_rule = {row["rule_id"]: row for row in rows}
    assert [row["rule_id"] for row in rows] == ["DOC-A", "DOC-B", "DOC-C"]
    assert by_rule["DOC-A"] == {
        "rule_id": "DOC-A",
        "eligible": 3,
        "checked": 2,
        "unassessed": 1,
        "reviewed": 0,
        "unreadable_pages": [4],
    }
    assert by_rule["DOC-B"]["eligible"] == 2
    assert by_rule["DOC-B"]["checked"] == 1
    assert by_rule["DOC-B"]["unreadable_pages"] == [2]


def test_document_level_failure_has_no_named_pages() -> None:
    rows = coverage_certificate(_records(), findings=[], reviews={})
    doc_c = next(row for row in rows if row["rule_id"] == "DOC-C")
    assert doc_c["eligible"] == 1
    assert doc_c["unassessed"] == 1
    assert doc_c["unreadable_pages"] == []


def test_reviewed_counts_findings_with_a_review_per_document() -> None:
    findings = [_finding("F-1", "DOC-A", "DOC-B"), _finding("F-2", "DOC-A", "DOC-A")]
    reviews = {
        "F-1": _review("F-1", ReviewStatus.CONFIRMED),
        "F-2": _review("F-2", ReviewStatus.OPEN),
    }
    rows = coverage_certificate(_records(), findings=findings, reviews=reviews)
    by_rule = {row["rule_id"]: row for row in rows}
    assert by_rule["DOC-A"]["reviewed"] == 1
    assert by_rule["DOC-B"]["reviewed"] == 1
    assert by_rule["DOC-C"]["reviewed"] == 0


def test_a_review_on_a_document_pair_counts_each_document_once() -> None:
    findings = [_finding("F-3", "DOC-A", "DOC-A")]
    reviews = {"F-3": _review("F-3", ReviewStatus.NOT_USEFUL)}
    rows = coverage_certificate(_records(), findings=findings, reviews=reviews)
    assert next(row for row in rows if row["rule_id"] == "DOC-A")["reviewed"] == 1
