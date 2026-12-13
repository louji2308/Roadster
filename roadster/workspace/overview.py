"""The run overview: what one stored run found and read, summed from its view.

Every number is a count taken from the stored view. The server sums here and the UI only groups
and draws what comes back. Nothing is estimated, and no severity, verdict or compliance is decided.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable

from contracts.models import (
    LabelledCount,
    OverviewCounts,
    OverviewCoverage,
    OverviewDocument,
    RunOverviewResponse,
    Severity,
    Verdict,
)
from roadster.match.lineage import lineage_groups
from roadster.workspace.view import WorkspaceView

_SEPARATOR = re.compile(r"[\\/]")


def _base_name(path: str) -> str:
    """The file name only: a path from either separator style loses its folders."""
    return _SEPARATOR.split(path)[-1]


def _labelled(keys: Iterable[str], counted: Counter[str]) -> list[LabelledCount]:
    return [LabelledCount(key=key, count=counted[key]) for key in keys]


NOT_REPORTED = "not reported"


def _inputs(view: WorkspaceView) -> dict[str, dict[str, str]]:
    """The run record's input rows by document id; a run stored without them reads "not reported"."""
    inputs = {str(item["doc_id"]): item for item in view.run_record.get("inputs", [])}
    return {doc_id: inputs.get(doc_id, {}) for doc_id in view.documents}


def run_lineage(view: WorkspaceView) -> dict[str, str]:
    inputs = _inputs(view)
    return lineage_groups(
        (doc_id, _base_name(path), inputs[doc_id].get("document_type", NOT_REPORTED))
        for doc_id, path in view.documents.items()
    )


def build_overview(view: WorkspaceView) -> RunOverviewResponse:
    counts = view.counts
    inputs = _inputs(view)

    severity = Counter(item.severity.value for item in view.findings)
    verdict = Counter(item.verdict.value for item in view.findings)
    family = Counter(item.family for item in view.findings)

    doc_findings: Counter[str] = Counter()
    for item in view.findings:
        for doc_id in {anchor.doc_id for anchor in item.evidence_pair}:
            doc_findings[doc_id] += 1

    pages_read: Counter[str] = Counter()
    pages_unread: Counter[str] = Counter()
    for unit in view.units:
        if unit.unit != "page":
            continue
        if unit.status == "read":
            pages_read[unit.doc_id] += 1
        else:
            pages_unread[unit.doc_id] += 1

    doc_ids = sorted(view.documents)
    lineage = run_lineage(view)
    documents = [
        OverviewDocument(
            doc_id=doc_id,
            label=_base_name(view.documents[doc_id]),
            document_type=inputs[doc_id].get("document_type", NOT_REPORTED),
            revision=inputs[doc_id].get("revision", NOT_REPORTED),
            lineage_id=lineage.get(doc_id),
            findings=doc_findings[doc_id],
            pages_read=pages_read[doc_id],
            pages_unread=pages_unread[doc_id],
        )
        for doc_id in doc_ids
    ]

    return RunOverviewResponse(
        mode=view.mode,
        run_id=view.run_id,
        counts=OverviewCounts(
            files=counts["files"],
            readable_files=counts["readable_files"],
            not_read_files=counts["not_read_files"],
            documents_attempted=counts["documents_attempted"],
            documents_read=counts["documents_read"],
            claims=counts["claims"],
            findings=counts["findings"],
            candidates=counts["candidates"],
            pages_read=counts["pages_read"],
            pages_unread=counts["pages_unread"],
        ),
        coverage=OverviewCoverage(
            eligible=sum(record.eligible for record in view.coverage),
            checked=sum(record.checked for record in view.coverage),
            unassessed=sum(record.unassessed for record in view.coverage),
            abstained=sum(len(record.abstained) for record in view.coverage),
        ),
        by_severity=_labelled((item.value for item in Severity), severity),
        by_verdict=_labelled((item.value for item in Verdict), verdict),
        by_family=[LabelledCount(key=key, count=family[key]) for key in sorted(family)],
        documents=documents,
        abstentions=len(view.abstentions),
        abstentions_recorded=view.abstentions_recorded,
        runtime_seconds=view.runtime_seconds,
    )
