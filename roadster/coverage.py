"""Coverage certificate: per document, what extraction could and could not read.

Input is the extraction record file written by the pipeline:
`{"records": [{"doc_id": str, "unit": "page"|"sheet"|"document", "ref": int|str|null,
"status": "read"|"abstained", "claims": int, "reason": str|null}]}`.
One record per page or sheet; a document that could not be opened has one `document` record.
"""

from __future__ import annotations

from typing import Any

from contracts.models import CoverageRecord

NOT_RUN = "not run"
SCORED = "scored"
READ = "read"
ABSTAINED = "abstained"


def build_coverage(extraction: dict[str, Any] | None, *, mode: str = "SYNTHETIC") -> dict[str, Any]:
    """Build the coverage payload. `extraction=None` means no extraction was recorded."""
    if extraction is None:
        return {"mode": mode, "status": NOT_RUN, "documents": [], "totals": None}

    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in extraction["records"]:
        grouped.setdefault(str(record["doc_id"]), []).append(record)

    documents: list[dict[str, Any]] = []
    for doc_id, records in grouped.items():
        units = sorted(records, key=lambda item: (str(item["unit"]), str(item["ref"])))
        unreadable = sorted(
            int(item["ref"])
            for item in units
            if item["status"] == ABSTAINED and item["unit"] == "page"
        )
        record = CoverageRecord(
            rule_id=doc_id,
            eligible=len(units),
            checked=sum(1 for item in units if item["status"] == READ),
            unassessed=sum(1 for item in units if item["status"] == ABSTAINED),
            reviewed=0,
            unreadable_pages=unreadable,
        )
        documents.append(
            {
                **record.model_dump(mode="json"),
                "claims": sum(int(item["claims"]) for item in units),
                "units": [
                    {
                        "unit": item["unit"],
                        "ref": item["ref"],
                        "status": item["status"],
                        "claims": int(item["claims"]),
                        "reason": item["reason"],
                    }
                    for item in units
                ],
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
