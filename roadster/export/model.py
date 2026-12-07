"""The rows an officer export carries, built only from one workspace's findings and review trail.

Nothing here is hard-coded: an export has the findings the run raised, the evidence each one
cites, the review status the officer recorded, and the coverage the run reported. A run that
raised nothing exports an empty list with that stated.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from contracts.models import Anchor, CoverageRecord, Finding, PdfLocation

MACHINE_LINE = "MACHINE-GENERATED \u2014 FOR OFFICER REVIEW"
NOT_AN_APPROVAL = "No finding is approved by this file; the review trail in the workbench records the officer's decisions."
PROTOTYPE_LINE = "Prototype; confers no right or preference in any NHAI procurement."
EMPTY_LINE = "This run raised no observations."


@dataclass(frozen=True)
class ExportRow:
    finding_id: str
    rule_id: str
    family: str
    severity: str
    verdict: str
    confidence: str
    values: str
    observation: str
    governing_source: str
    suggested_action: str
    evidence_a: str
    evidence_b: str
    review_status: str


@dataclass(frozen=True)
class CoverageLine:
    rule_id: str
    eligible: int
    checked: int
    unassessed: int
    reviewed: int


@dataclass(frozen=True)
class ExportContext:
    project_code: str
    mode: str
    rows: tuple[ExportRow, ...]
    coverage: tuple[CoverageLine, ...]

    @property
    def synthetic(self) -> bool:
        return self.mode == "SYNTHETIC"


def anchor_label(anchor: Anchor) -> str:
    location = anchor.location
    if isinstance(location, PdfLocation):
        where = f"page {location.page}"
    else:
        where = f"sheet {location.sheet} cell {location.cell}"
    return f"{anchor.doc_id} rev {anchor.revision}, {where}"


def _row(finding: Finding, review_status: str) -> ExportRow:
    evidence = [anchor_label(anchor) for anchor in finding.evidence_pair]
    return ExportRow(
        finding_id=finding.id,
        rule_id=finding.rule_id,
        family=finding.family,
        severity=finding.severity.value,
        verdict=finding.verdict.value,
        confidence=f"{finding.confidence:.2f}",
        values=" / ".join(value.literal for value in finding.values),
        observation=finding.observation_text,
        governing_source=finding.governing_source or "not stated",
        suggested_action=finding.suggested_action,
        evidence_a=evidence[0] if evidence else "not provided",
        evidence_b=evidence[1] if len(evidence) > 1 else "not provided",
        review_status=review_status,
    )


def build_context(
    project_code: str,
    mode: str,
    findings: Iterable[Finding],
    status_of: Callable[[str], str],
    coverage: Iterable[CoverageRecord],
) -> ExportContext:
    rows = tuple(_row(finding, status_of(finding.id)) for finding in findings)
    lines = tuple(
        CoverageLine(
            rule_id=record.rule_id,
            eligible=record.eligible,
            checked=record.checked,
            unassessed=record.unassessed,
            reviewed=record.reviewed,
        )
        for record in coverage
    )
    return ExportContext(project_code=project_code, mode=mode, rows=rows, coverage=lines)
