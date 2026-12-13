"""End-to-end run on one staged package: ingest, extract, ledger, engines, skeptic.

Every step writes one artifact under ``.private/pipeline-run`` and is skipped when its input key and
output content hash are unchanged (see ``roadster.pipeline.cache``). Nothing here decides a
finding: engines emit candidates, the Skeptic challenges them, severity comes from policy.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from contracts.models import (
    Candidate,
    Claim,
    DocType,
    Document,
    Finding,
    Mode,
    Provenance,
    UnmappedHeader,
)

from roadster import REPO_ROOT, REVIEW_NOTICE
from roadster.extract.pages import PAGE_READER_VERSION, PageReader
from roadster.ledger.repository import Repository
from roadster.match.structure_links import (
    comparison_matches,
    link_structures,
    rekey_for_engines,
    structures_of,
)
from roadster.pagemap.store import PageStore
from roadster.pipeline.cache import (
    StepCache,
    key_for,
    read_json,
    sha256_file,
    write_json,
)
from roadster.pipeline.engines import (
    SKEPTIC_MODULE,
    Abstention,
    RunContext,
    discover_engines,
    run_engines,
    skeptic_source,
)
from roadster.pipeline.extract import (
    EXTRACT_VERSION,
    INGEST_VERSION,
    LEDGER_VERSION,
    PackageDocument,
    claims_payload,
    describe,
    extract_package,
    ingest,
    load_claims,
    project_from,
    read_manifest,
    unmapped_rows,
    write_ledger,
)
from roadster.pipeline.preflight import drop_cross_document, package_refusal
from roadster.registry.loader import LoadedRegistry, RegistryError, load_registry
from roadster.skeptic import Unchallenged
from roadster.skeptic.refutations import SkepticContext

ENGINES_VERSION = "4"
SKEPTIC_VERSION = "5"
# A rule with no card checks the document against itself (its own sums, numbers, chainages).
# The governing source is primary, so these rules may raise CRITICAL or MAJOR (PLAN D-20).
INTERNAL_PROVENANCE = Provenance.A
DEFAULT_OUT = REPO_ROOT / ".private" / "pipeline-run"
EXTRACTION_FILE = "extraction.json"
PAGE_MAP_FILE = "pagemap.json"
ABSTENTIONS_FILE = "abstentions.json"
LINKS_FILE = "links.json"
SKEPTIC_ABSTENTIONS_FILE = "skeptic-abstentions.json"
STEPS = ("ingest", "extract", "ledger", "engines", "skeptic")


@dataclass(frozen=True)
class RunResult:
    counts: dict[str, int]
    steps: dict[str, str]
    notes: tuple[str, ...]
    findings_path: Path


def run_pipeline(
    *,
    package: Path,
    out: Path | None = None,
    progress: Callable[[str], None] | None = None,
    page_store: Path | None = None,
    disabled_families: frozenset[str] = frozenset(),
) -> RunResult:
    """Run every step on one staged package.

    `disabled_families` switches candidate families off after the engines run (ablation, P10-10).
    A run with families disabled is recorded in its notes and keyed separately in the cache.

    `page_store` is where page artifacts live. It should be a folder that outlives one run (the
    workspace's own store) so a resubmission only re-reads changed pages; by default it sits under
    `out`, which is enough to stop a document being read twice inside one run.
    """
    out = out if out is not None else DEFAULT_OUT
    if not (package / "manifest.json").is_file():
        raise FileNotFoundError(f"no staged package at {package}")
    out.mkdir(parents=True, exist_ok=True)
    cache = StepCache(out)
    steps: dict[str, str] = {}
    notes: list[str] = []

    def report(step: str) -> None:
        if progress is not None:
            progress(step)

    report("ingest")
    manifest = read_manifest(package)
    project = project_from(manifest)
    documents = ingest(package, manifest)
    lineage = _lineage_of(manifest)
    for document in documents:
        if document.type == DocType.OTHER:
            notes.append(
                f"document {document.id} has no recognised DPR type; its values are not compared"
            )
    ingest_path = out / "ingest.json"
    write_json(ingest_path, [describe(item) for item in documents])
    steps["ingest"] = "ran"
    ingest_key = key_for("ingest", INGEST_VERSION, sha256_file(ingest_path))

    report("extract")
    claims_path = out / "claims.json"
    extract_key = key_for("extract", EXTRACT_VERSION, PAGE_READER_VERSION, ingest_key)
    extraction_path = out / EXTRACTION_FILE
    page_map_path = out / PAGE_MAP_FILE
    pages = PageStore(page_store if page_store is not None else out / "page-store")
    reader = PageReader(pages)
    if cache.cached("extract", extract_key, claims_path):
        payload = read_json(claims_path)
        statuses, claims = load_claims(payload)
        records = payload["records"]
        unmapped_data = list(payload.get("unmapped", []))
        steps["extract"] = "cached"
    else:
        unmapped_items: list[UnmappedHeader] = []
        statuses, claims, records = extract_package(documents, unmapped_items, reader=reader)
        unmapped_data = unmapped_rows(unmapped_items)
        write_json(claims_path, claims_payload(statuses, claims, records, unmapped_data))
        write_json(page_map_path, reader.page_map_payload())
        cache.record("extract", extract_key, claims_path)
        steps["extract"] = "ran"
    write_json(
        extraction_path,
        {"mode": manifest["mode"], "records": records, "unmapped": unmapped_data},
    )
    if not page_map_path.is_file():
        write_json(
            page_map_path,
            {
                "version": PAGE_READER_VERSION,
                "summary": {"pages": 0, "classes": {}, "cost": {}},
                "documents": [],
                "pages": [],
                "note": "the extraction step was cached and this run recorded no page map",
            },
        )

    report("ledger")
    ledger_path = out / "ledger.sqlite"
    ledger_key = key_for("ledger", LEDGER_VERSION, extract_key)
    if cache.cached("ledger", ledger_key, ledger_path, check_content=False):
        steps["ledger"] = "cached"
    else:
        write_ledger(ledger_path, project, _document_rows(documents), claims)
        cache.record("ledger", ledger_key, ledger_path, check_content=False)
        steps["ledger"] = "ran"

    report("engines")
    discovery = discover_engines()
    notes.extend(discovery.notes)
    engine_sources = [
        f"{item.name}:{sha256_file(item.source) if item.source else 'none'}"
        for item in discovery.engines
    ]
    try:
        registry = load_registry()
    except RegistryError as exc:
        notes.append(f"registry: not loaded ({exc}); rule cards and provisions were not applied")
        registry = LoadedRegistry(provisions=(), cards=(), bindings={})
    ctx = RunContext(
        claims=tuple(claims),
        provisions=registry.provisions,
        project_code=project.code,
        bid_date=project.bid_date,
        document_types={document.id: document.type.value for document in documents},
        mode=Mode(manifest["mode"]),
        document_lineage=lineage,
    )
    refusal = package_refusal(claims)
    if refusal is not None:
        notes.append(
            f"package: {refusal} — the documents name more than one project, so "
            "cross-document checks were skipped"
        )
    links = link_structures(structures_of(claims), lineage)
    write_json(out / LINKS_FILE, [asdict(item) for item in links])
    notes.append(
        "links: "
        f"{sum(1 for item in links if item.status == 'LINKED')} linked, "
        f"{sum(1 for item in links if item.status == 'REVISION')} revision link(s), "
        f"{sum(1 for item in links if item.status == 'TYPE_CONFLICT')} type conflict(s), "
        f"{sum(1 for item in links if item.status == 'CHAINAGE_CONFLICT')} chainage conflict(s), "
        f"{sum(1 for item in links if item.status == 'AMBIGUOUS')} ambiguous match(es), "
        f"{sum(1 for item in links if item.status == 'UNLINKED')} unlinked structure(s)"
    )
    candidates_path = out / "candidates.json"
    abstentions_path = out / ABSTENTIONS_FILE
    disabled = sorted(disabled_families)
    engines_key = key_for(
        "engines", ENGINES_VERSION, extract_key, engine_sources, disabled, sorted(lineage.items())
    )
    engines_failed = False
    abstentions: list[Abstention] = []
    if cache.cached("engines", engines_key, candidates_path) and abstentions_path.is_file():
        candidates = [Candidate.model_validate(item) for item in read_json(candidates_path)]
        abstentions = [
            Abstention(item["rule_id"], item["reason"], tuple(item["claim_ids"]))
            for item in read_json(abstentions_path)
        ]
        steps["engines"] = "cached"
    else:
        notes_before_engines = len(notes)
        linked_claims = rekey_for_engines(claims, links)
        linked_ctx = replace(
            ctx,
            claims=tuple(linked_claims),
            structure_matches=comparison_matches(claims, links, linked_claims),
        )
        candidates = run_engines(discovery.engines, linked_ctx, notes, abstentions)
        engines_failed = len(notes) != notes_before_engines
        if disabled:
            candidates, removed = apply_disabled_families(candidates, disabled_families)
            notes.append(f"ablation: families disabled for this run: {', '.join(disabled)}; "
                         f"{removed} candidate(s) removed")
        if refusal is not None:
            candidates, dropped = drop_cross_document(candidates, claims)
            notes.append(f"package: {dropped} cross-document candidate(s) dropped ({refusal})")
            abstentions.append(Abstention("PACKAGE", refusal))
        write_json(candidates_path, [item.model_dump(mode="json") for item in candidates])
        write_json(abstentions_path, [asdict(item) for item in abstentions])
        if not engines_failed:
            cache.record("engines", engines_key, candidates_path)
        steps["engines"] = "ran"

    report("skeptic")
    findings_path = out / "findings.json"
    source = skeptic_source()
    skeptic_state = "absent" if source is None else sha256_file(source)
    skeptic_key = key_for("skeptic", SKEPTIC_VERSION, engines_key, skeptic_state)
    skeptic_abstentions_path = out / SKEPTIC_ABSTENTIONS_FILE
    if source is None:
        notes.append("skeptic: roadster.skeptic not on main; no findings were challenged")
        findings: list[Finding] = []
        steps["skeptic"] = "absent"
    elif (
        not engines_failed
        and cache.cached("skeptic", skeptic_key, findings_path)
        and skeptic_abstentions_path.is_file()
    ):
        findings = [Finding.model_validate(item) for item in read_json(findings_path)["findings"]]
        steps["skeptic"] = "cached"
    else:
        findings, unchallenged = _run_skeptic(candidates, ctx, registry, documents)
        write_json(skeptic_abstentions_path, [asdict(item) for item in _as_abstentions(unchallenged)])
        steps["skeptic"] = "ran"

    if steps["skeptic"] != "cached":
        counts = _counts(statuses, claims, candidates, findings)
        write_json(
            findings_path,
            {
                "notice": REVIEW_NOTICE,
                "mode": manifest["mode"],
                "skeptic": skeptic_state,
                "counts": counts,
                "findings": [item.model_dump(mode="json") for item in findings],
            },
        )
        if source is not None and not engines_failed:
            cache.record("skeptic", skeptic_key, findings_path)

    with Repository.open(ledger_path) as repository:
        for candidate in candidates:
            repository.add_candidate(candidate)
        for finding in findings:
            repository.add_finding(finding)

    return RunResult(
        counts=_counts(statuses, claims, candidates, findings),
        steps=steps,
        notes=tuple(notes),
        findings_path=findings_path,
    )


def _lineage_of(manifest: dict[str, Any]) -> dict[str, str]:
    """The revision series the staged manifest names: document id -> series id (empty when none)."""
    raw = manifest.get("lineage")
    if not isinstance(raw, dict):
        return {}
    return {str(doc): str(series) for doc, series in raw.items() if isinstance(series, str)}


def _document_rows(documents: list[PackageDocument]) -> list[Document]:
    return [
        Document(id=item.id, type=item.type, revision=item.revision, sha256=item.sha256)
        for item in documents
        if item.sha256
    ]


def _run_skeptic(
    candidates: list[Candidate],
    ctx: RunContext,
    registry: LoadedRegistry,
    documents: list[PackageDocument],
) -> tuple[list[Finding], list[Unchallenged]]:
    module = importlib.import_module(SKEPTIC_MODULE)
    provenance = {card.id: card.provenance for card in registry.cards}
    for candidate in candidates:
        provenance.setdefault(candidate.rule_id, INTERNAL_PROVENANCE)
    skeptic_context = SkepticContext(
        provisions=ctx.provisions, bid_date=ctx.bid_date, provenance=provenance
    )
    pdfs = {
        (document.id, document.revision): document.path
        for document in documents
        if document.path.suffix.lower() == ".pdf"
    }
    if not pdfs:
        findings, unchallenged = module.run_detailed(candidates, ctx.claims, ctx=skeptic_context)
        return list(findings), list(unchallenged)

    from roadster.extract.region_reads import PdfRegionReader

    with ExitStack() as resources:
        findings, unchallenged = module.run_detailed(
            candidates, ctx.claims, ctx=skeptic_context, region_reader=PdfRegionReader(pdfs, resources)
        )
    return list(findings), list(unchallenged)


def apply_disabled_families(
    candidates: list[Candidate], disabled: frozenset[str] | set[str]
) -> tuple[list[Candidate], int]:
    """Keep the candidates whose family is not disabled; return them and the count removed."""
    kept = [candidate for candidate in candidates if candidate.family not in disabled]
    return kept, len(candidates) - len(kept)


def _as_abstentions(unchallenged: list[Unchallenged]) -> list[Abstention]:
    """A candidate the Skeptic could not challenge is recorded as an abstention (AGENTS 2.6)."""
    return [Abstention(item.rule_id, item.reason, item.claim_ids) for item in unchallenged]


def _counts(
    statuses: dict[str, str],
    claims: list[Claim],
    candidates: list[Candidate],
    findings: list[Finding],
) -> dict[str, int]:
    read = sum(1 for status in statuses.values() if status == "OK")
    return {
        "documents": len(statuses),
        "documents_read": read,
        "documents_abstained": len(statuses) - read,
        "claims": len(claims),
        "claims_empty": sum(1 for claim in claims if claim.empty_state is not None),
        "candidates": len(candidates),
        "findings": len(findings),
    }
