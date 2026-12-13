"""The rows an officer export carries, built only from one workspace's findings and review trail.

Nothing here is hard-coded: an export has the findings the run raised, the evidence each one
cites, the review status the officer recorded, and the coverage the run reported. A run that
raised nothing exports an empty list with that stated.

A calculated finding (a derived length or a BOQ line amount) also carries its comparison and the
source of every operand. Both are rebuilt here, once, from the claims the finding cites in the
same workspace view, so the PDF and the workbook print identical text.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from contracts.models import Anchor, Claim, CoverageRecord, Finding, FindingValue, PdfLocation

from roadster.skeptic.comparison import Comparison, comparison_from_claims

MACHINE_LINE = "MACHINE-GENERATED \u2014 FOR OFFICER REVIEW"
NOT_AN_APPROVAL = "No finding is approved by this file; the review trail in the workbench records the officer's decisions."
PROTOTYPE_LINE = "Prototype; confers no right or preference in any NHAI procurement."
EMPTY_LINE = "This run raised no observations."
NOT_DETERMINED = "not determined"
NO_RUN_RECORD = "run record not supplied to this export"
NO_CALCULATION = "none: the stated values are compared directly"
COMPARISON_UNAVAILABLE = "not determined: the cited claims are not in this workspace view"
LOCATION_UNAVAILABLE = "location not available: the cited claim is not in this workspace view"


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
    comparison: str
    sources: str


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


def anchor_label(anchor: Anchor, names: Mapping[str, str] | None = None) -> str:
    """Where a value was read. ``names`` maps a document id to its file name, when the run recorded one."""
    location = anchor.location
    if isinstance(location, PdfLocation):
        where = f"page {location.page}"
    else:
        where = f"sheet {location.sheet} cell {location.cell}"
    document = (names or {}).get(anchor.doc_id, anchor.doc_id)
    return f"{document} rev {anchor.revision}, {where}"


def readable_observation(text: str, names: Mapping[str, str] | None) -> str:
    """The finding's wording with each document id replaced by the file name the package gave it."""
    for doc_id in sorted(names or {}, key=len, reverse=True):
        text = text.replace(doc_id, (names or {})[doc_id])
    return text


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


def _comparison(
    finding: Finding, claims: Mapping[str, Claim] | None
) -> tuple[Comparison | None, str]:
    """The calculation behind a finding and its text, rebuilt from the claims it cites."""
    if claims is None:
        return None, COMPARISON_UNAVAILABLE
    cited = [claims.get(value.claim_id) for value in finding.values]
    found = [claim for claim in cited if claim is not None]
    if len(found) != len(cited):
        return None, COMPARISON_UNAVAILABLE
    comparison = comparison_from_claims(found)
    return comparison, comparison.summary if comparison is not None else NO_CALCULATION


def _sources(
    finding: Finding,
    claims: Mapping[str, Claim] | None,
    comparison: Comparison | None,
    names: Mapping[str, str] | None = None,
) -> str:
    """Every cited operand with its own source location; the pair anchors stand in if unlocated."""
    labels = (
        {operand.claim.id: operand.label for operand in comparison.operands}
        if comparison is not None
        else {}
    )
    lines: list[str] = []
    for index, value in enumerate(finding.values):
        claim = None if claims is None else claims.get(value.claim_id)
        if claim is not None:
            where = anchor_label(claim.anchor, names)
        elif index < len(finding.evidence_pair):
            where = anchor_label(finding.evidence_pair[index], names)
        else:
            where = LOCATION_UNAVAILABLE
        label = labels.get(value.claim_id, f"source {index + 1}")
        lines.append(f"{label}: {_value_label(value)} ({where})")
    return "; ".join(lines)


def _row(
    finding: Finding,
    review_status: str,
    claims: Mapping[str, Claim] | None = None,
    names: Mapping[str, str] | None = None,
) -> ExportRow:
    evidence = [anchor_label(anchor, names) for anchor in finding.evidence_pair]
    comparison, comparison_text = _comparison(finding, claims)
    return ExportRow(
        finding_id=finding.id,
        rule_id=finding.rule_id,
        family=finding.family,
        severity=finding.severity.value,
        verdict=finding.verdict.value,
        confidence_level=finding.confidence_level,
        values=" / ".join(_value_label(value) for value in finding.values),
        observation=readable_observation(finding.observation_text, names),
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
        comparison=comparison_text,
        sources=_sources(finding, claims, comparison, names),
    )


def build_context(
    project_code: str,
    mode: str,
    findings: Iterable[Finding],
    status_of: Callable[[str], str],
    coverage: Iterable[CoverageRecord],
    run_record: Mapping[str, Any] | None = None,
    claims: Iterable[Claim] | None = None,
    document_names: Mapping[str, str] | None = None,
) -> ExportContext:
    """``claims`` is the workspace view's claim list; operands are looked up in it by claim ID.

    ``document_names`` maps a document id to the file name the package gave it, so evidence cites a file.
    """
    by_id = None if claims is None else {claim.id: claim for claim in claims}
    rows = tuple(_row(finding, status_of(finding.id), by_id, document_names) for finding in findings)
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
