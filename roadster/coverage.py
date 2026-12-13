"""Coverage certificate: what extraction could and could not read, per rule and per document.

Input is the extraction record file written by the pipeline:
`{"records": [{"doc_id": str, "unit": "page"|"sheet"|"document", "ref": int|str|null,
"status": "read"|"abstained", "claims": int, "reason": str|null}]}`.
One record per page or sheet; a document that could not be opened has one `document` record.

Per rule (`rules`): a rule depends on a document when the document carries a claim the rule's engine
reads (its RuleSpec). Eligible counts the units of those documents. Checked counts their read units
when the rule's engine ran in the run; everything else is unassessed, with the reason. Unreadable
pages are the abstained pages of those documents. A page that carries no claim of a rule is not
attributed to that rule; it stays visible in the document records.

Per document (`documents`): one row per document with its units, as the run recorded them.

Abstentions (`abstentions`, PLAN D-31) are what an engine declined to judge. They are listed per rule
(`rules[].abstained`, the reasons) and grouped (`abstained`: rule_id, reason, count). They do not
change the checked counts: an abstention is a coverage entry, not a finding.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from contracts.models import Claim, CoveragePageClass, CoverageRecord, UnassessedPage

from roadster.ledger.units import unit_input
from roadster.pipeline.engines import Abstention
from roadster.registry.loader import load_bindings, load_rule_cards
from roadster.skeptic.policy import load_policy

NOT_RUN = "not run"
SCORED = "scored"
READ = "read"
ABSTAINED = "abstained"
NOT_REQUESTED_REASON = "the reader did not request this page in this run"
CODE_LIMIT = "CODE-LIMIT"
CHAINAGE_ATTRIBUTES = frozenset({"chainage", "kmz_marker", "tcs_from", "tcs_to"})
COUNT_ATTRIBUTE = "structure_count"
EDITION_ATTRIBUTE = "edition_citation"


@dataclass(frozen=True)
class RuleInput:
    """The claims a rule's engine reads: by entity type, by attribute, or by attribute prefix."""

    entity_types: frozenset[str] = frozenset()
    attributes: frozenset[str] = frozenset()
    attribute_prefixes: tuple[str, ...] = ()
    unit_comparison: bool = False

    def matches(self, claim: Claim) -> bool:
        return (
            claim.entity_type in self.entity_types
            or claim.attribute in self.attributes
            or claim.attribute.startswith(self.attribute_prefixes)
            or (self.unit_comparison and unit_input(claim))
        )


@dataclass(frozen=True)
class RuleSpec:
    inputs: RuleInput
    family: str


RULE_INPUTS: dict[str, RuleInput] = {
    "ARITH-TOTAL": RuleInput(attributes=frozenset({"project_length_km"}), attribute_prefixes=("boq_",)),
    "NUM-WORDS": RuleInput(attributes=frozenset({"cost_in_words", "cost_in_figures"})),
    "DERIVATION": RuleInput(entity_types=frozenset({"project_limit", "stated_length"})),
    "CHAIN-ORDER": RuleInput(attributes=CHAINAGE_ATTRIBUTES),
    "CHAIN-LIMIT": RuleInput(attributes=CHAINAGE_ATTRIBUTES),
    "INTERVAL-GAP": RuleInput(entity_types=frozenset({"tcs_interval"})),
    "COUNT-MISMATCH": RuleInput(attributes=frozenset({COUNT_ATTRIBUTE})),
    "ATTR-DRIFT": RuleInput(
        attributes=CHAINAGE_ATTRIBUTES | {COUNT_ATTRIBUTE, EDITION_ATTRIBUTE}
    ),
    "BASIS-MIX": RuleInput(attributes=CHAINAGE_ATTRIBUTES),
    "EDITION-CITE": RuleInput(attributes=frozenset({EDITION_ATTRIBUTE})),
    "BOQ-DUP": RuleInput(attribute_prefixes=("boq_",)),
    "BOQ-UNIT": RuleInput(attribute_prefixes=("boq_",)),
    "BOQ-QTY-LENGTH": RuleInput(attribute_prefixes=("boq_",)),
    "IDENTITY": RuleInput(entity_types=frozenset({"project_identity"})),
    "WORKBOOK-ERROR": RuleInput(entity_types=frozenset({"workbook_cell"})),
    "KMZ-SPACING": RuleInput(entity_types=frozenset({"structure_chainage", "kmz_placemark"})),
    "PREC-AMBIGUOUS": RuleInput(
        attributes=CHAINAGE_ATTRIBUTES | {COUNT_ATTRIBUTE, EDITION_ATTRIBUTE}
    ),
    "XREF-DANGLING": RuleInput(
        attributes=frozenset(
            {"cross_reference", "table_caption", "figure_caption", "drawing_number",
             "annexure_heading", "section_heading", "schedule_caption"}
        )
    ),
    "REVISION-CHANGE": RuleInput(),
    "UNIT-MISMATCH": RuleInput(unit_comparison=True),
    "ALIGNMENT-LENGTH": RuleInput(attributes=frozenset({"alignment_length_m", "chainage_span_m"})),
    "STRUCT-MISSING": RuleInput(attributes=frozenset({"structure_type"})),
    "SPAN-LIMIT": RuleInput(attributes=frozenset({"span_m"})),
    "CLEARANCE-LIMIT": RuleInput(attributes=frozenset({"vertical_clearance_m"})),
}


def default_specs() -> dict[str, RuleSpec]:
    """Every rule the engines can emit: the severity policy's rules plus the rule cards.

    A rule card is emitted by the compliance engine (family CODE-LIMIT) through its binding.
    A rule with no entry in RULE_INPUTS raises KeyError, so a missing mapping cannot read as clean.
    """
    bindings = load_bindings()
    all_binding_attributes = frozenset(binding.claim_attribute for binding in bindings.values())
    specs: dict[str, RuleSpec] = {}
    for rule_id in load_policy().rules:
        if rule_id == CODE_LIMIT:
            specs[rule_id] = RuleSpec(RuleInput(attributes=all_binding_attributes), CODE_LIMIT)
        else:
            specs[rule_id] = RuleSpec(RULE_INPUTS[rule_id], rule_id)
    for card in load_rule_cards():
        binding = bindings.get(card.id)
        attributes = frozenset() if binding is None else frozenset({binding.claim_attribute})
        specs[card.id] = RuleSpec(RuleInput(attributes=attributes), CODE_LIMIT)
    return specs


def build_coverage(
    extraction: dict[str, Any] | None,
    *,
    mode: str = "REAL",
    claims: Iterable[Claim] = (),
    failed_families: frozenset[str] = frozenset(),
    specs: Mapping[str, RuleSpec] | None = None,
    abstentions: Iterable[Abstention] = (),
    page_map: Mapping[str, Any] | None = None,
    document_shas: Mapping[str, str] | None = None,
    disabled_families: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Build the coverage payload. `extraction=None` means no extraction was recorded.

    `page_map` is the run's `pagemap.json` and `document_shas` maps a document id to its file hash.
    Together they add the per-page-class certificate (``pages``) and the unassessed pages with their
    reason (``unassessed_pages``), which the document and rule records cannot show because they do
    not know how a page was read (TODO U-1-04).
    """
    if extraction is None:
        return {
            "mode": mode,
            "status": NOT_RUN,
            "documents": [],
            "rules": [],
            "totals": None,
            "abstained": [],
            "pages": [],
            "unassessed_pages": [],
        }
    recorded = list(abstentions)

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
        documents.append(
            {
                "rule_id": doc_id,
                "eligible": len(units),
                "checked": sum(1 for item in units if item["status"] == READ),
                "unassessed": sum(1 for item in units if item["status"] == ABSTAINED),
                "reviewed": 0,
                "unreadable_pages": unreadable,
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

    active = specs if specs is not None else default_specs()
    rules = _rule_rows(active, list(claims), grouped, failed_families, recorded, disabled_families)
    totals = {
        key: sum(doc[key] for doc in documents) for key in ("eligible", "checked", "unassessed")
    }
    page_classes, unassessed_pages = _page_classes(page_map or {}, document_shas or {}, grouped)
    return {
        "mode": mode,
        "status": SCORED,
        "documents": documents,
        "rules": rules,
        "totals": totals,
        "abstained": _abstained_groups(recorded),
        "pages": [row.model_dump(mode="json") for row in page_classes],
        "unassessed_pages": [row.model_dump(mode="json") for row in unassessed_pages],
    }


def _page_classes(
    page_map: Mapping[str, Any],
    document_shas: Mapping[str, str],
    grouped: Mapping[str, list[dict[str, Any]]],
) -> tuple[list[CoveragePageClass], list[UnassessedPage]]:
    """Per page class: processed, unreadable, not requested; plus each unassessed page's reason."""
    entries = page_map.get("pages") or []
    by_sha = {digest: doc_id for doc_id, digest in document_shas.items() if digest}
    units: dict[tuple[str, int], dict[str, Any]] = {}
    for doc_id, records in grouped.items():
        for record in records:
            if record.get("unit") == "page":
                units[(doc_id, int(record["ref"]))] = record
    counts: dict[str, dict[str, int]] = {}
    unassessed: list[UnassessedPage] = []
    for entry in entries:
        page_class = str(entry.get("class") or "UNKNOWN")
        row = counts.setdefault(page_class, {"processed": 0, "unreadable": 0, "not_requested": 0})
        owner: str | None = by_sha.get(str(entry.get("file_sha") or ""))
        page = int(entry.get("page_index") or 0)
        unit = units.get((owner, page)) if owner is not None else None
        if unit is None:
            row["not_requested"] += 1
            unassessed.append(
                UnassessedPage(
                    doc_id=owner or "unknown",
                    page=page,
                    page_class=page_class,
                    reason=NOT_REQUESTED_REASON,
                )
            )
        elif unit.get("status") == READ:
            row["processed"] += 1
        else:
            row["unreadable"] += 1
            unassessed.append(
                UnassessedPage(
                    doc_id=str(owner),
                    page=page,
                    page_class=page_class,
                    reason=str(unit.get("reason") or f"page class {page_class} could not be read"),
                )
            )
    classes = [
        CoveragePageClass(page_class=name, **values) for name, values in sorted(counts.items())
    ]
    return classes, unassessed


def _abstained_groups(recorded: list[Abstention]) -> list[dict[str, Any]]:
    counts = Counter((item.rule_id, item.reason) for item in recorded)
    return [
        {"rule_id": rule_id, "reason": reason, "count": count}
        for (rule_id, reason), count in sorted(counts.items())
    ]


def _rule_rows(
    specs: Mapping[str, RuleSpec],
    claims: list[Claim],
    grouped: dict[str, list[dict[str, Any]]],
    failed_families: frozenset[str],
    recorded: list[Abstention],
    disabled_families: frozenset[str] = frozenset(),
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for rule_id in sorted(specs):
        spec = specs[rule_id]
        documents = sorted({claim.anchor.doc_id for claim in claims if spec.inputs.matches(claim)})
        units = [unit for doc_id in documents for unit in grouped.get(doc_id, [])]
        abstained = [unit for unit in units if unit["status"] == ABSTAINED]
        reasons = sorted({item.reason for item in recorded if item.rule_id == rule_id})
        disabled = spec.family in disabled_families
        engine_ran = spec.family not in failed_families and not disabled
        checked = sum(1 for unit in units if unit["status"] == READ) if engine_ran else 0
        unassessed = len(units) - checked
        reason: str | None = None
        if unassessed and disabled:
            reason = (
                f"the {spec.family} family was disabled for this run (ablation): not checked, "
                "and not a clean result"
            )
        elif unassessed and not engine_ran:
            reason = (
                f"the {spec.family} engine failed in this run; its candidates were abstained"
            )
        elif unassessed:
            reason = f"{len(abstained)} unit(s) of its documents could not be read"
        rows.append(
            {
                "rule_id": rule_id,
                "eligible": len(units),
                "checked": checked,
                "unassessed": unassessed,
                "reviewed": 0,
                "unreadable_pages": sorted(
                    {int(unit["ref"]) for unit in abstained if unit["unit"] == "page"}
                ),
                "unassessed_reason": reason,
                "documents": documents,
                "abstained": reasons,
            }
        )
    return rows


def coverage_records(coverage: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the per-document CoverageRecord fields, for the document certificate."""
    keys = ("rule_id", "eligible", "checked", "unassessed", "reviewed", "unreadable_pages")
    return [{key: doc[key] for key in keys} for doc in coverage["documents"]]


def rule_coverage_records(coverage: dict[str, Any]) -> list[CoverageRecord]:
    """Return one CoverageRecord per rule, with the reason and the documents it depends on."""
    return [CoverageRecord.model_validate(row) for row in coverage["rules"]]
