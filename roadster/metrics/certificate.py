"""Coverage certificate: per rule, what was eligible, checked, unassessed and reviewed.

The rows come from a run's coverage records. `reviewed` is counted here from the officer's
review actions: a finding counts once for each document in its evidence pair, when its review
status is anything other than OPEN. Unreadable pages are named as the coverage record gives them.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Any

from contracts.models import CoverageRecord, Finding, Review, ReviewStatus

from roadster.skeptic.engine import finding_rule_ids


def rule_reviewed(
    records: Iterable[CoverageRecord],
    findings: Iterable[Finding],
    reviews: Mapping[str, Review],
) -> list[CoverageRecord]:
    """Each rule's record with `reviewed` set to the rule's findings that have a review (not OPEN).

    A finding counts for each rule it carries and for its family.
    """
    reviewed_findings = [
        finding
        for finding in findings
        if (review := reviews.get(finding.id)) is not None and review.status is not ReviewStatus.OPEN
    ]
    return [
        record.model_copy(
            update={
                "reviewed": sum(
                    1
                    for finding in reviewed_findings
                    if record.rule_id in finding_rule_ids(finding) or record.rule_id == finding.family
                )
            }
        )
        for record in records
    ]


def coverage_certificate(
    records: Iterable[CoverageRecord],
    findings: Iterable[Finding],
    reviews: Mapping[str, Review],
) -> list[dict[str, Any]]:
    reviewed: Counter[str] = Counter()
    for finding in findings:
        review = reviews.get(finding.id)
        if review is None or review.status is ReviewStatus.OPEN:
            continue
        for doc_id in {anchor.doc_id for anchor in finding.evidence_pair}:
            reviewed[doc_id] += 1
    rows = [
        {
            "rule_id": record.rule_id,
            "eligible": record.eligible,
            "checked": record.checked,
            "unassessed": record.unassessed,
            "reviewed": reviewed[record.rule_id],
            "unreadable_pages": list(record.unreadable_pages),
        }
        for record in records
    ]
    return sorted(rows, key=lambda row: str(row["rule_id"]))
