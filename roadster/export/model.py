"""The rows an officer export carries, built only from one workspace's findings and review trail.

Nothing here is hard-coded: an export has the findings the run raised, the evidence each one
cites, the review status the officer recorded, and the coverage the run reported. A run that
raised nothing exports an empty list with that stated.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from contracts.models import Anchor, CoverageRecord, Finding, FindingValue, PdfLocation

MACHINE_LINE = "MACHINE-GENERATED \u2014 FOR OFFICER REVIEW"
NOT_AN_APPROVAL = "No finding is approved by this file; the review trail in the workbench records the officer's decisions."
PROTOTYPE_LINE = "Prototype; confers no right or preference in any NHAI procurement."
EMPTY_LINE = "This run raised no observations."
NOT_DETERMINED = "not determined"
NO_RUN_RECORD = "run record not supplied to this export"


@dataclass(frozen=True)
class ExportRow:
    finding_id: str
    rule_id: str
    family: str
    severity: str
    verdict: str
    confidence_level: str
    values: str
    observation: str
    governing_source: str
    suggested_action: str
    evidence_a: str
    evidence_b: str
    review_status: str
    rounding: str


@dataclass(frozen=True)
class CoverageLine:
    rule_id: str
    eligible: int
    checked: int
    unassessed: int
    reviewed: int
    abstained: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExportContext:
    project_code: str
    mode: str
    rows: tuple[ExportRow, ...]
    coverage: tuple[CoverageLine, ...]
    run_record: Mapping[str, Any] | None = field(default=None)


def anchor_label(anchor: Anchor) -> str:
    location = anchor.location
    if isinstance(location, PdfLocation):
        where = f"page {location.page}"
    else:
        where = f"sheet {location.sheet} cell {location.cell}"
    return f"{anchor.doc_id} rev {anchor.revision}, {where}"


def _value_label(value: FindingValue) -> str:
    return f"{value.literal} {value.unit}" if value.unit else value.literal


def run_record_lines(record: Mapping[str, Any] | None) -> list[tuple[str, str]]:
    """The run record as (field path, value) pairs, nested keys joined with dots; no document text."""
    if not record:
        return [("run record", NO_RUN_RECORD)]
    lines: list[tuple[str, str]] = []

    def walk(path: str, value: Any) -> None:
        if isinstance(value, Mapping):
            for key, item in value.items():
                walk(f"{path}.{key}" if path else str(key), item)
        elif isinstance(value, list):
            if not value:
                lines.append((path, "none"))
            for index, item in enumerate(value):
                walk(f"{path}[{index}]", item)
        else:
            lines.append((path, "not recorded" if value is None else str(value)))

    walk("", record)
    return lines


def _row(finding: Finding, review_status: str) -> ExportRow:
    evidence = [anchor_label(anchor) for anchor in finding.evidence_pair]
    return ExportRow(
        finding_id=finding.id,
        rule_id=finding.rule_id,
        family=finding.family,
        severity=finding.severity.value,
        verdict=finding.verdict.value,
        confidence_level=finding.confidence_level,
        values=" / ".join(_value_label(value) for value in finding.values),
        observation=finding.observation_text,
        governing_source=finding.governing_source or NOT_DETERMINED,
        suggested_action=finding.suggested_action,
        evidence_a=evidence[0] if evidence else "not provided",
        evidence_b=evidence[1] if len(evidence) > 1 else "not provided",
        review_status=review_status,
        rounding=(
            f"{finding.rounding.stage}: {finding.rounding.decimal_places} dp, "
            f"{finding.rounding.mode}"
            if finding.rounding is not None
            else NOT_DETERMINED
        ),
    )


def build_context(
    project_code: str,
    mode: str,
    findings: Iterable[Finding],
    status_of: Callable[[str], str],
    coverage: Iterable[CoverageRecord],
    run_record: Mapping[str, Any] | None = None,
) -> ExportContext:
    rows = tuple(_row(finding, status_of(finding.id)) for finding in findings)
    lines = tuple(
        CoverageLine(
            rule_id=record.rule_id,
            eligible=record.eligible,
            checked=record.checked,
            unassessed=record.unassessed,
            reviewed=record.reviewed,
            abstained=tuple(record.abstained),
        )
        for record in coverage
    )
    return ExportContext(
        project_code=project_code, mode=mode, rows=rows, coverage=lines, run_record=run_record
    )
