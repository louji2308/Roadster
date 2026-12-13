"""Precedence engine: which source governs a conflict at DPR stage, from registry/precedence.yaml.

A conflict between two documents is resolved only when exactly one of the two documents is a
schedule that the registry names for the issue the claim concerns. Otherwise the engine emits a
PRECEDENCE AMBIGUOUS candidate and the system abstains (registry ambiguity: abstain). The result
is a prediction at DPR stage (prediction_at_dpr_stage: true), never a verdict.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import yaml
from contracts.models import Basis, Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.ledger.keys import LOCAL_ROW_ATTRIBUTES, is_document_local
from roadster.ledger.units import values_differ
from roadster.match.structure_links import StructureMatches, matches_for
from roadster.pipeline.engines import record_abstention

RULE_AMBIGUOUS = "PREC-AMBIGUOUS"
NO_SINGLE_SOURCE = "PRECEDENCE AMBIGUOUS: NO SINGLE GOVERNING SOURCE"
DEFAULT_PATH = Path(__file__).resolve().parents[3] / "registry" / "precedence.yaml"

# Attributes compared across entity keys (a count or a citation has no per-structure key).
CROSS_ENTITY = frozenset({"structure_count", "edition_citation"})
CHAINAGE_ATTRS = frozenset({"chainage", "kmz_marker"})
_ISSUE_BY_ENTITY = {
    "PROJECT": "proposed_works",
    "FACILITY": "facilities",
    "DEVIATION": "standards_and_deviations",
    "STANDARD": "standards_and_deviations",
}


@dataclass(frozen=True)
class PrecedenceRegistry:
    issue_schedule_map: dict[str, tuple[str, ...]]
    ambiguity: str
    prediction_at_dpr_stage: bool


@lru_cache(maxsize=4)
def load_precedence(path: Path = DEFAULT_PATH) -> PrecedenceRegistry:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if payload.get("prediction_at_dpr_stage") is not True:
        raise ValueError("precedence registry must declare prediction_at_dpr_stage: true")
    return PrecedenceRegistry(
        issue_schedule_map={k: tuple(v) for k, v in payload["issue_schedule_map"].items()},
        ambiguity=str(payload["ambiguity"]),
        prediction_at_dpr_stage=True,
    )


def issue_of(claim: Claim) -> str | None:
    """The issue a claim concerns; structures split by basis (existing vs proposed)."""

    if claim.entity_type == "STRUCTURE":
        if claim.basis is Basis.EXISTING:
            return "existing_site_facts"
        if claim.basis is Basis.DESIGN:
            return "proposed_works"
        return None
    return _ISSUE_BY_ENTITY.get(claim.entity_type)


def _resolve(
    left: Claim,
    right: Claim,
    document_types: dict[str, str],
    registry: PrecedenceRegistry,
) -> tuple[str | None, str | None]:
    """(governing schedule, None) when one schedule governs the pair, else (None, reason)."""

    issue_left, issue_right = issue_of(left), issue_of(right)
    issue = issue_left or issue_right
    if issue is None or (issue_left and issue_right and issue_left != issue_right):
        return None, NO_SINGLE_SOURCE
    governors = registry.issue_schedule_map.get(issue, ())
    held = [document_types.get(claim.anchor.doc_id) for claim in (left, right)]
    present = [kind for kind in held if kind in governors]
    if len(present) == 1:
        return present[0], None
    if len(present) == 2 and present[0] == present[1]:
        return None, f"PRECEDENCE AMBIGUOUS: two documents of type {present[0]}"
    if not present and governors:
        missing = "/".join(governors)
        return None, f"PRECEDENCE AMBIGUOUS: governing source missing, no document of type {missing}"
    return None, NO_SINGLE_SOURCE


def governing_schedule(
    left: Claim,
    right: Claim,
    document_types: dict[str, str],
    registry: PrecedenceRegistry,
) -> str | None:
    """The one schedule type that governs this pair, or None when precedence is ambiguous."""

    return _resolve(left, right, document_types, registry)[0]


def _value(claim: Claim) -> Decimal | str | None:
    if claim.chainage_m is not None:
        return claim.chainage_m
    if claim.value_decimal is not None:
        return claim.value_decimal
    if claim.value_text is None:
        return None
    text = " ".join(claim.value_text.split()).lower()
    return text or None


def _conflicts(
    claims: tuple[Claim, ...], lineage: dict[str, str], matches: StructureMatches
) -> Iterator[tuple[Claim, Claim]]:
    groups: dict[tuple[str, ...], list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.attribute in LOCAL_ROW_ATTRIBUTES or _value(claim) is None:
            continue
        key: tuple[str, ...]
        if claim.attribute in CROSS_ENTITY:
            key = (claim.attribute,)
        elif is_document_local(claim.entity_key):
            continue
        elif claim.attribute in CHAINAGE_ATTRS:
            key = ("chainage", claim.entity_key)
        else:
            key = (claim.attribute, claim.entity_key)
        groups[key].append(claim)
    for key in sorted(groups):
        for left, right in combinations(groups[key], 2):
            if left.anchor.doc_id == right.anchor.doc_id:
                continue
            series = lineage.get(left.anchor.doc_id)
            if series and series == lineage.get(right.anchor.doc_id):
                continue
            if {left.basis, right.basis} == {Basis.DESIGN, Basis.EXISTING}:
                continue  # EXISTING vs DESIGN is a legitimate difference, not a source conflict
            if values_differ(left, right, _value(left), _value(right)):
                if len(key) > 1 and (reason := matches.abstention(left, right)):
                    record_abstention(RULE_AMBIGUOUS, reason, (left.id, right.id))
                    continue
                yield left, right


def _mode(ctx: RunContext) -> Mode:
    return ctx.mode


@register_engine("precedence", (RULE_AMBIGUOUS,))
class PrecedenceEngine:
    def run(self, ctx: RunContext) -> list[Candidate]:
        registry = load_precedence()
        document_types: dict[str, str] = dict(getattr(ctx, "document_types", {}) or {})
        mode = _mode(ctx)
        out: list[Candidate] = []
        lineage = getattr(ctx, "document_lineage", {}) or {}
        claims = tuple(ctx.claims)
        for left, right in _conflicts(claims, lineage, matches_for(ctx, claims)):
            _, reason = _resolve(left, right, document_types, registry)
            if reason is not None:
                out.append(
                    Candidate(
                        rule_id=RULE_AMBIGUOUS,
                        family=RULE_AMBIGUOUS,
                        claim_ids=[left.id, right.id],
                        reason_code=reason,
                        mode=mode,
                    )
                )
        return out


engine = PrecedenceEngine()
