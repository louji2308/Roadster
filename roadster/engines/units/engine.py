from __future__ import annotations

from collections import defaultdict
from itertools import combinations

from contracts.models import Basis, Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.ledger.units import comparable_quantities, source_unit, unit_input, unit_key
from roadster.match.structure_links import matches_for
from roadster.pipeline.engines import record_abstention

RULE = "UNIT-MISMATCH"

@register_engine("units", ("UNIT-MISMATCH",))
class UnitMismatchEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        claims = tuple(ctx.claims)
        matches = matches_for(ctx, claims)
        groups: dict[tuple[str, str], list[Claim]] = defaultdict(list)
        for claim in claims:
            if not unit_input(claim):
                continue
            groups[(claim.entity_key, claim.attribute)].append(claim)
        out: list[Candidate] = []
        lineage = getattr(ctx, "document_lineage", {}) or {}
        for items in groups.values():
            units = {unit_key(c.unit) for c in items}
            if len(units) <= 1:
                continue
            for left, right in combinations(items, 2):
                if left.anchor.doc_id == right.anchor.doc_id:
                    continue
                if {left.basis, right.basis} == {Basis.EXISTING, Basis.DESIGN}:
                    continue
                left_series = lineage.get(left.anchor.doc_id)
                if left_series and left_series == lineage.get(right.anchor.doc_id):
                    continue
                if unit_key(left.unit) == unit_key(right.unit):
                    continue
                a, b = source_unit(left), source_unit(right)
                if a is None or b is None:
                    record_abstention(RULE, "source units could not be resolved", [left.id, right.id])
                    continue
                if a == b:
                    continue
                if a.canonical == b.canonical:
                    values = comparable_quantities(left, right)
                    if values is None:
                        record_abstention(RULE, "quantities could not be converted", [left.id, right.id])
                        continue
                    if values[0] == values[1]:
                        continue
                if reason := matches.abstention(left, right):
                    record_abstention(RULE, reason, (left.id, right.id))
                    continue
                out.append(
                    Candidate(
                        rule_id=RULE,
                        family=RULE,
                        claim_ids=[left.id, right.id],
                        reason_code="UNIT_MISMATCH",
                        mode=self.mode,
                    )
                )
        return out


engine = UnitMismatchEngine()
