"""Coverage certificate: per document and page, what extraction could and could not read.

Input is the extraction record file written by the pipeline:
`{"documents": [{"doc_id": str, "pages": [{"page": int, "kind": str}]}]}`.
A page is checked when its kind is `text`; every other page is named as unassessed.
"""

from __future__ import annotations

from typing import Any

from contracts.models import CoverageRecord

NOT_RUN = "not run"
SCORED = "scored"
CHECKED_KIND = "text"


def build_coverage(extraction: dict[str, Any] | None, *, mode: str = "SYNTHETIC") -> dict[str, Any]:
    """Build the coverage payload. `extraction=None` means no extraction was recorded."""
    if extraction is None:
        return {"mode": mode, "status": NOT_RUN, "documents": [], "totals": None}

    documents: list[dict[str, Any]] = []
    for document in extraction["documents"]:
        pages = sorted(document["pages"], key=lambda item: item["page"])
        unreadable = [p["page"] for p in pages if p["kind"] != CHECKED_KIND]
        record = CoverageRecord(
            rule_id=str(document["doc_id"]),
            eligible=len(pages),
            checked=len(pages) - len(unreadable),
            unassessed=len(unreadable),
            reviewed=0,
            unreadable_pages=unreadable,
        )
        documents.append(
            {
                **record.model_dump(mode="json"),
                "pages": [{"page": p["page"], "kind": p["kind"]} for p in pages],
            }
        )

    totals = {
        key: sum(doc[key] for doc in documents) for key in ("eligible", "checked", "unassessed")
    }
    return {"mode": mode, "status": SCORED, "documents": documents, "totals": totals}


def coverage_records(coverage: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the CoverageRecord fields only, for the scoreboard's coverage list."""
    keys = ("rule_id", "eligible", "checked", "unassessed", "reviewed", "unreadable_pages")
    return [{key: doc[key] for key in keys} for doc in coverage["documents"]]
