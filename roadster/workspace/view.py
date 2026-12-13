"""The per-workspace view: what one run found, in the shape the API serves.

The view is built once from the pipeline output of a run and written as ``view.json``. Every
finding and claim identifier is scoped to its workspace (a short hash of the project id), so a
finding or claim from one project can never be looked up through another. Coverage lists every
file in the package: the ones the pipeline read, and the ones it could not read with the reason.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from contracts.models import (
    AbstentionRecord,
    Asset,
    Candidate,
    Claim,
    CoveragePageClass,
    CoverageRecord,
    CoverageUnit,
    DocType,
    DocumentCoverageRecord,
    Finding,
    Mode,
    PdfLocation,
    Project,
    UnassessedPage,
    UnmappedHeader,
)
from roadster.coverage import build_coverage
from roadster.ledger.keys import LOCAL_ROW_ATTRIBUTES
from roadster.pipeline.cache import read_json, sha256_file, write_json
from roadster.pipeline.engines import Abstention, discover_engines, skeptic_source
from roadster.pipeline.extract import EXTRACT_VERSION, INGEST_VERSION, LEDGER_VERSION
from roadster.pipeline.run import ENGINES_VERSION, SKEPTIC_VERSION
from roadster.registry.loader import RegistryError, load_registry
from roadster.skeptic.policy import load_policy
from roadster.workspace.classify import PACKAGE_MANIFEST, READABLE
from roadster.workspace.packages import InventoryItem

VIEW_FILE = "view.json"
SUMMARY_FILE = "view-summary.json"
VIEW_SCHEMA = "roadster.workspace-view/2"
NOT_ATTEMPTED = "NOT_ATTEMPTED"
UNSCORED_REASON = "No reference answers exist for this package, so no accuracy is measured."

REASON_TEXT = {
    "raster": "scanned page with no text layer; not read",
    "unreadable": "page could not be read",
    "UNREADABLE": "the document could not be opened or parsed",
    "NOT_TABULAR": "no tables the pipeline reads in this format",
    "MISSING": "listed in the package but the file is missing",
    "DIGEST_MISMATCH": "the file changed after it was listed",
    "UNSUPPORTED": "format not read by the pipeline",
    NOT_ATTEMPTED: "found in the package but not passed to the pipeline",
}


@dataclass(frozen=True)
class WorkspaceView:
    project_id: str
    mode: Mode
    run_id: str
    counts: dict[str, int]
    steps: dict[str, str]
    notes: list[str]
    findings: list[Finding]
    claims: list[Claim]
    assets: list[Asset]
    coverage: list[CoverageRecord]
    units: list[CoverageUnit]
    unmapped: list[UnmappedHeader]
    assurance: dict[str, Any]
    documents: dict[str, str]
    run_record: dict[str, Any] = field(default_factory=dict)
    runtime_seconds: float | None = None
    document_coverage: list[DocumentCoverageRecord] = field(default_factory=list)
    page_classes: list[CoveragePageClass] = field(default_factory=list)
    unassessed_pages: list[UnassessedPage] = field(default_factory=list)
    abstentions: list[AbstentionRecord] = field(default_factory=list)
    abstentions_recorded: bool = False


def _scope_token(project_id: str) -> str:
    return hashlib.sha256(project_id.encode("utf-8")).hexdigest()[:8]


def _reason(code: str | None) -> str:
    if code is None:
        return "not read"
    return REASON_TEXT.get(code, code)


def _blocked_by_document(out: Path, claims: list[Claim]) -> dict[str, int]:
    """Candidates the run derived from each document (the findings its type did not let through)."""
    path = out / "candidates.json"
    if not path.is_file():
        return {}
    document_of = {claim.id: claim.anchor.doc_id for claim in claims}
    counts: dict[str, int] = {}
    for item in read_json(path):
        candidate = Candidate.model_validate(item)
        for doc_id in {document_of[ref] for ref in candidate.claim_ids if ref in document_of}:
            counts[doc_id] = counts.get(doc_id, 0) + 1
    return counts


def _coverage_rows(
    coverage: dict[str, Any], items: list[InventoryItem], blocked: dict[str, int]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    typed = {item.doc_id: item.document_type for item in items if item.doc_id}

    def flags(doc_id: str) -> dict[str, Any]:
        unconfirmed = typed.get(doc_id) == DocType.OTHER.value
        return {
            "blocked_findings": blocked.get(doc_id, 0) if unconfirmed else 0,
            "type_unconfirmed": unconfirmed,
        }

    records: list[dict[str, Any]] = []
    units: list[dict[str, Any]] = []
    attempted: set[str] = set()
    for document in coverage["documents"]:
        attempted.add(document["rule_id"])
        records.append(
            {
                **{
                    key: document[key]
                    for key in ("rule_id", "eligible", "checked", "unassessed", "reviewed", "unreadable_pages")
                },
                **flags(document["rule_id"]),
            }
        )
        for unit in document["units"]:
            abstained = unit["status"] == "abstained"
            units.append(
                {
                    "doc_id": document["rule_id"],
                    "unit": unit["unit"],
                    "ref": unit["ref"],
                    "status": unit["status"],
                    "claims": unit["claims"],
                    "reason": _reason(unit["reason"]) if abstained else None,
                }
            )
    for item in items:
        if item.status == PACKAGE_MANIFEST or item.doc_id is None:
            continue
        if item.status == READABLE and item.doc_id in attempted:
            continue
        reason = item.reason if item.status != READABLE else NOT_ATTEMPTED
        records.append(
            {
                "rule_id": item.doc_id,
                "eligible": 1,
                "checked": 0,
                "unassessed": 1,
                "reviewed": 0,
                "unreadable_pages": [],
                **flags(item.doc_id),
            }
        )
        units.append(
            {
                "doc_id": item.doc_id,
                "unit": "document",
                "ref": None,
                "status": "abstained",
                "claims": 0,
                "reason": _reason(reason),
            }
        )
    records.sort(key=lambda row: str(row["rule_id"]))
    return records, units


ABLATION_NOTE = "ablation: families disabled for this run: "


def _disabled_families(notes: list[str]) -> frozenset[str]:
    """Families the run was told to switch off (P10-10), read from the run note the pipeline writes."""
    for note in notes:
        if note.startswith(ABLATION_NOTE):
            names = note[len(ABLATION_NOTE):].split(";")[0]
            return frozenset(name.strip() for name in names.split(",") if name.strip())
    return frozenset()


def _failed_families(notes: list[str]) -> frozenset[str]:
    """Rule families whose engine failed in this run: their candidates were abstained."""
    failed: set[str] = set()
    for item in discover_engines().engines:
        if any(note.startswith(f"engines: {item.name} failed") for note in notes):
            failed.update(getattr(item.engine, "families", ()))
    return frozenset(failed)


def _rule_records(
    coverage: dict[str, Any], items: list[InventoryItem], blocked: dict[str, int]
) -> list[CoverageRecord]:
    typed = {item.doc_id: item.document_type for item in items if item.doc_id}
    records: list[CoverageRecord] = []
    for row in coverage["rules"]:
        unconfirmed = [
            doc_id for doc_id in row["documents"] if typed.get(doc_id) == DocType.OTHER.value
        ]
        records.append(
            CoverageRecord.model_validate(
                {
                    **row,
                    "blocked_findings": sum(blocked.get(doc_id, 0) for doc_id in unconfirmed),
                    "type_unconfirmed": bool(unconfirmed),
                }
            )
        )
    return records


def _document_record(row: dict[str, Any]) -> DocumentCoverageRecord:
    return DocumentCoverageRecord(
        doc_id=row["rule_id"],
        eligible=row["eligible"],
        checked=row["checked"],
        unassessed=row["unassessed"],
        unreadable_pages=row["unreadable_pages"],
        blocked_findings=row["blocked_findings"],
        type_unconfirmed=row["type_unconfirmed"],
    )


ABSTENTION_FILES = ("abstentions.json", "skeptic-abstentions.json")


def _abstention_records(
    out: Path, claims: list[Claim], scoped: Callable[[str], str]
) -> list[dict[str, Any]]:
    """The abstentions the run kept, with claim ids scoped like every claim id in the view.

    ``doc_ids`` are the documents of the cited claims that are in the view; ``pdf_claim_ids`` are the
    cited claims whose anchor is a PDF page. A claim id the view does not hold stays in ``claim_ids``.
    """
    by_id = {claim.id: claim for claim in claims}
    records: list[dict[str, Any]] = []
    for name in ABSTENTION_FILES:
        if not (out / name).is_file():
            continue
        for item in read_json(out / name):
            ids = [scoped(ref) for ref in item["claim_ids"]]
            cited = [by_id[ref] for ref in ids if ref in by_id]
            records.append(
                AbstentionRecord(
                    rule_id=item["rule_id"],
                    reason=item["reason"],
                    claim_ids=ids,
                    pdf_claim_ids=[
                        claim.id for claim in cited if isinstance(claim.anchor.location, PdfLocation)
                    ],
                    doc_ids=sorted({claim.anchor.doc_id for claim in cited}),
                ).model_dump(mode="json")
            )
    return records


def run_record(items: list[InventoryItem], mode: Mode) -> dict[str, Any]:
    """Versions, registry counts and input digests of one run. No document text is included."""
    engines = discover_engines().engines
    source = skeptic_source()
    try:
        registry = load_registry()
        provisions: int | None = len(registry.provisions)
        cards: int | None = len(registry.cards)
    except RegistryError:
        provisions = cards = None
    return {
        "mode": mode.value,
        "engines": [
            {
                "name": item.name,
                "engine_id": str(getattr(item.engine, "engine_id", item.name)),
                "source_sha256": sha256_file(item.source) if item.source else None,
            }
            for item in engines
        ],
        "versions": {
            "ingest": INGEST_VERSION,
            "extract": EXTRACT_VERSION,
            "ledger": LEDGER_VERSION,
            "engines": ENGINES_VERSION,
            "skeptic": SKEPTIC_VERSION,
        },
        "skeptic_source_sha256": None if source is None else sha256_file(source),
        "registry": {
            "severity_policy_version": load_policy().version,
            "provisions": provisions,
            "rule_cards": cards,
            "records": None if provisions is None or cards is None else provisions + cards,
        },
        "inputs": [
            {
                "doc_id": item.doc_id,
                "document_type": item.document_type,
                "revision": item.revision,
                "sha256": item.sha256,
            }
            for item in items
            if item.status == READABLE
        ],
    }


def build_view(
    out: Path,
    project: Project,
    items: list[InventoryItem],
    mode: Mode,
    steps: dict[str, str],
    notes: list[str],
    pipeline_counts: dict[str, int],
) -> dict[str, Any]:
    token = _scope_token(project.id)

    def scoped(identifier: str) -> str:
        return f"{identifier}~{token}"

    findings_bytes = (out / "findings.json").read_bytes()
    findings = [
        _scope_finding(Finding.model_validate(item), scoped)
        for item in read_json(out / "findings.json")["findings"]
    ]
    raw_claims = [Claim.model_validate(item) for item in read_json(out / "claims.json")["claims"]]
    claims = [
        claim.model_copy(
            update={"id": scoped(claim.id), "derived_from": [scoped(ref) for ref in claim.derived_from]}
        )
        for claim in raw_claims
    ]
    extraction = read_json(out / "extraction.json")
    page_map_path = out / "pagemap.json"
    page_map = read_json(page_map_path) if page_map_path.is_file() else None
    abstentions = [
        Abstention(item["rule_id"], item["reason"], tuple(item["claim_ids"]))
        for name in ABSTENTION_FILES
        if (out / name).is_file()
        for item in read_json(out / name)
    ]
    abstention_records = _abstention_records(out, claims, scoped)
    coverage = build_coverage(
        extraction,
        mode=mode.value,
        claims=raw_claims,
        failed_families=_failed_families(notes),
        disabled_families=_disabled_families(notes),
        abstentions=abstentions,
        page_map=page_map,
        document_shas={item.doc_id: item.sha256 for item in items if item.doc_id},
    )
    blocked = _blocked_by_document(out, raw_claims)
    document_rows, units = _coverage_rows(coverage, items, blocked)
    rule_records = _rule_records(coverage, items, blocked)
    document_records = [_document_record(row) for row in document_rows]
    unmapped = [UnmappedHeader.model_validate(item) for item in extraction.get("unmapped", [])]

    run_id = f"run-{hashlib.sha256(findings_bytes).hexdigest()[:12]}"
    pages = [unit for unit in units if unit["unit"] == "page"]
    counts = {
        "files": len(items),
        "readable_files": sum(1 for item in items if item.status == READABLE),
        "not_read_files": sum(
            1 for item in items if item.status not in (READABLE, PACKAGE_MANIFEST)
        ),
        "documents_attempted": pipeline_counts.get("documents", 0),
        "documents_read": pipeline_counts.get("documents_read", 0),
        "claims": len(claims),
        "findings": len(findings),
        "candidates": pipeline_counts.get("candidates", 0),
        "pages_read": sum(1 for unit in pages if unit["status"] == "read"),
        "pages_unread": sum(1 for unit in pages if unit["status"] == "abstained"),
    }
    record_dicts = [record.model_dump(mode="json") for record in rule_records]
    assurance = {
        "mode": mode.value,
        "run_id": run_id,
        "status": "unscored",
        "accuracy_state": "UNSCORED",
        "accuracy": None,
        "coverage": record_dicts,
        "families": [],
        "misses": [],
        "hard_negatives": None,
        "reason": UNSCORED_REASON,
    }
    payload = {
        "schema": VIEW_SCHEMA,
        "project_id": project.id,
        "mode": mode.value,
        "run_id": run_id,
        "counts": counts,
        "steps": steps,
        "notes": notes,
        "findings": [item.model_dump(mode="json") for item in findings],
        "claims": [item.model_dump(mode="json") for item in claims],
        "assets": [],
        "documents": {item.doc_id: item.path for item in items if item.doc_id and item.status == READABLE},
        "coverage": {
            "records": record_dicts,
            "documents": [record.model_dump(mode="json") for record in document_records],
            "units": units,
            "pages": coverage["pages"],
            "unassessed_pages": coverage["unassessed_pages"],
        },
        "unmapped_headers": [item.model_dump(mode="json") for item in unmapped],
        "assurance": assurance,
        "abstentions": abstention_records,
        "run_record": run_record(items, mode),
    }
    return payload


def _scope_finding(finding: Finding, scoped: Callable[[str], str]) -> Finding:
    values = [value.model_copy(update={"claim_id": scoped(value.claim_id)}) for value in finding.values]
    return finding.model_copy(update={"id": scoped(finding.id), "values": values})


def write_view(run_dir: Path, payload: dict[str, Any]) -> None:
    path = run_dir / VIEW_FILE
    write_json(path, payload)
    write_json(
        run_dir / SUMMARY_FILE,
        {**payload, "claims": _finding_claims(payload), "view_stamp": path.stat().st_mtime_ns},
    )


def _finding_claims(payload: dict[str, Any]) -> list[dict[str, Any]]:
    cited = {value["claim_id"] for item in payload["findings"] for value in item["values"]}
    return [claim for claim in payload["claims"] if claim["id"] in cited] if cited else []


def load_view(run_dir: Path, *, all_claims: bool = True) -> WorkspaceView:
    path = run_dir / VIEW_FILE
    if not all_claims and (summary := run_dir / SUMMARY_FILE).is_file():
        try:
            payload = read_json(summary)
            if isinstance(payload, dict) and payload.get("view_stamp") == path.stat().st_mtime_ns:
                return _decode_view(payload)
        except (OSError, ValueError, KeyError, TypeError):
            pass  # The full view is authoritative if the summary is unreadable or stale.
    payload = read_json(path)
    if not all_claims and isinstance(payload, dict) and payload.get("schema") == VIEW_SCHEMA:
        payload["claims"] = _finding_claims(payload)
    return _decode_view(payload)


def _decode_view(payload: Any) -> WorkspaceView:
    if not isinstance(payload, dict) or payload.get("schema") != VIEW_SCHEMA:
        raise ValueError("workspace view has an unknown schema")
    coverage = payload["coverage"]
    runtime = payload.get("runtime_seconds")
    claims = [Claim.model_validate(item) for item in payload["claims"]]
    local_ids = {claim.id for claim in claims if claim.attribute in LOCAL_ROW_ATTRIBUTES}
    findings = [Finding.model_validate(item) for item in payload["findings"]]
    # Older runs compared local row labels across documents. Keep the stored run and
    # review history intact while excluding those comparisons from the served view.
    findings = [
        item for item in findings
        if not (
            item.rule_id in {"ATTR-DRIFT", "PREC-AMBIGUOUS", "UNIT-MISMATCH"}
            and item.evidence_pair[0].doc_id != item.evidence_pair[1].doc_id
            and any(value.claim_id in local_ids for value in item.values)
        )
    ]
    counts = {str(key): int(value) for key, value in payload["counts"].items()}
    counts["findings"] = len(findings)
    return WorkspaceView(
        document_coverage=[
            DocumentCoverageRecord.model_validate(item) for item in coverage.get("documents", [])
        ],
        project_id=str(payload["project_id"]),
        mode=Mode(payload["mode"]),
        run_id=str(payload["run_id"]),
        counts=counts,
        steps={str(key): str(value) for key, value in payload["steps"].items()},
        notes=[str(note) for note in payload["notes"]],
        findings=findings,
        claims=claims,
        assets=[Asset.model_validate(item) for item in payload["assets"]],
        coverage=[CoverageRecord.model_validate(item) for item in coverage["records"]],
        units=[CoverageUnit.model_validate(item) for item in coverage["units"]],
        page_classes=[CoveragePageClass.model_validate(item) for item in coverage.get("pages", [])],
        unassessed_pages=[
            UnassessedPage.model_validate(item) for item in coverage.get("unassessed_pages", [])
        ],
        unmapped=[UnmappedHeader.model_validate(item) for item in payload["unmapped_headers"]],
        assurance=dict(payload["assurance"]),
        documents={str(key): str(value) for key, value in payload.get("documents", {}).items()},
        run_record=dict(payload.get("run_record") or {}),
        abstentions=[AbstentionRecord.model_validate(item) for item in payload.get("abstentions", [])],
        abstentions_recorded="abstentions" in payload,
        runtime_seconds=(
            float(runtime)
            if isinstance(runtime, int | float) and not isinstance(runtime, bool)
            else None
        ),
    )
