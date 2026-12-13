from __future__ import annotations

from collections import defaultdict
from itertools import combinations

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine


@register_engine("units", ("UNIT-MISMATCH",))
class UnitMismatchEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        groups: dict[tuple[str, str], list[Claim]] = defaultdict(list)
        for claim in ctx.claims:
            if claim.unit is None:
                continue
            groups[(claim.entity_key, claim.attribute)].append(claim)
        out: list[Candidate] = []
        for _key, items in groups.items():
            units = {c.unit for c in items}
            if len(units) <= 1:
                continue
            for left, right in combinations(items, 2):
                if left.anchor.doc_id == right.anchor.doc_id:
                    continue
                if left.unit == right.unit:
                    continue
                out.append(
                    Candidate(
                        rule_id="UNIT-MISMATCH",
                        family="UNIT-MISMATCH",
                        claim_ids=[left.id, right.id],
                        reason_code=f"UNIT_MISMATCH:{left.unit} vs {right.unit}",
                        mode=self.mode,
                    )
                )
        return out


engine = UnitMismatchEngine()
