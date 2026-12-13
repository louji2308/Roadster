"""STRUCT-MISSING, SPAN-LIMIT and CLEARANCE-LIMIT (P10-08).

STRUCT-MISSING: a structure (a table row with a type and a chainage) in one document that has no
counterpart in another document which lists structures of that type. It is flagged only when the
other document is clearly a list for that type (at least MIN_LIST structures of it) and lists
nothing of any type within NEAR_M metres of the structure's chainage. A document that lists
something close is a possible chainage drift or type conflict: that is abstained, not flagged.
Revisions of one document are never compared here (the revision engine reports those changes).

SPAN-LIMIT and CLEARANCE-LIMIT record abstentions while no governing threshold is configured.
Explicit vertical clearances can be read and cited in Coverage. The threshold is an officer decision.

The two numbers are heuristics, not code limits (PLAN D-62). Severity is capped at MINOR by the
severity policy because no provision backs the rule.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.match.structure_links import (
    CHAINAGE_ATTRIBUTE,
    LINKED,
    REVISION,
    ROW_ENTITY,
    TYPE_ATTRIBUTE,
    Structure,
    link_structures,
    structures_of,
)
from roadster.pipeline.engines import record_abstention

MIN_LIST = 3
NEAR_M = Decimal("100")
SPAN_ATTRIBUTE = "span_m"
CLEARANCE_ATTRIBUTE = "vertical_clearance_m"

RULE_MISSING = "STRUCT-MISSING"
RULE_SPAN = "SPAN-LIMIT"
RULE_CLEARANCE = "CLEARANCE-LIMIT"

SPAN_REASON = (
    "no provision gives a span limit; the limit needs an officer decision (source and value), "
    "so span claims are not compared"
)
CLEARANCE_REASON = (
    "no document yields a vertical clearance claim and no provision gives a clearance limit, "
    "so clearances are not checked"
)
CLEARANCE_LIMIT_MISSING = "vertical clearance was read; no governing clearance limit is registered"


def _claim_ids(claims: tuple[Claim, ...]) -> dict[tuple[str, str], list[str]]:
    """The type and chainage claim ids of each (document, row key), for the evidence of a candidate."""
    ids: dict[tuple[str, str], list[str]] = defaultdict(list)
    for claim in claims:
        if claim.entity_type == ROW_ENTITY and claim.attribute in (TYPE_ATTRIBUTE, CHAINAGE_ATTRIBUTE):
            ids[(claim.anchor.doc_id, claim.entity_key)].append(claim.id)
    return ids


@register_engine("structures", (RULE_MISSING, RULE_SPAN, RULE_CLEARANCE))
class StructureChecks:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        claims = tuple(ctx.claims)
        structures = structures_of(list(claims))
        self._record_unrunnable(claims, structures)
        return self._missing(claims, structures, getattr(ctx, "document_lineage", {}) or {})

    def _record_unrunnable(self, claims: tuple[Claim, ...], structures: list[Structure]) -> None:
        spans = [claim.id for claim in claims if claim.attribute == SPAN_ATTRIBUTE]
        if spans:
            record_abstention(RULE_SPAN, SPAN_REASON, spans)
        clearances = [
            claim.id for claim in claims
            if claim.attribute == CLEARANCE_ATTRIBUTE and claim.value_decimal is not None
        ]
        if clearances:
            record_abstention(RULE_CLEARANCE, CLEARANCE_LIMIT_MISSING, clearances)
        elif structures:
            record_abstention(RULE_CLEARANCE, CLEARANCE_REASON)

    def _missing(
        self,
        claims: tuple[Claim, ...],
        structures: list[Structure],
        lineage: dict[str, str],
    ) -> list[Candidate]:
        links = link_structures(structures, lineage)
        linked = {
            member for link in links if link.status in (LINKED, REVISION) for member in link.members
        }
        by_doc: dict[str, list[Structure]] = defaultdict(list)
        for item in structures:
            by_doc[item.doc_id].append(item)
        ids = _claim_ids(claims)
        out: list[Candidate] = []
        for doc_id, items in sorted(by_doc.items()):
            for item in items:
                if (item.doc_id, item.key) in linked or item.chainage_m is None or not item.structure_type:
                    continue
                for other_id, others in sorted(by_doc.items()):
                    if other_id == doc_id or self._same_series(lineage, doc_id, other_id):
                        continue
                    outcome = self._against(item, others)
                    evidence = ids.get((doc_id, item.key), [])
                    if outcome == "missing" and evidence:
                        out.append(
                            Candidate(
                                rule_id=RULE_MISSING,
                                family=RULE_MISSING,
                                claim_ids=evidence,
                                reason_code=f"STRUCT_MISSING_IN:{other_id}",
                                mode=self.mode,
                            )
                        )
                    elif outcome == "near" and evidence:
                        record_abstention(
                            RULE_MISSING,
                            f"another document lists a structure within {NEAR_M} m but not at this "
                            "chainage: a chainage drift or type conflict, not judged as missing",
                            evidence,
                        )
        return out

    @staticmethod
    def _same_series(lineage: dict[str, str], left: str, right: str) -> bool:
        series = lineage.get(left)
        return series is not None and series == lineage.get(right)

    @staticmethod
    def _against(item: Structure, others: list[Structure]) -> str:
        """'missing', 'near' or 'unknown' for one structure against one other document's structures."""
        same_type = [other for other in others if other.structure_type == item.structure_type]
        if len(same_type) < MIN_LIST or item.chainage_m is None:
            return "unknown"
        close = [
            other
            for other in others
            if other.chainage_m is not None and abs(other.chainage_m - item.chainage_m) <= NEAR_M
        ]
        return "near" if close else "missing"


engine = StructureChecks()
