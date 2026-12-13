from __future__ import annotations

from collections import defaultdict
from itertools import combinations

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine


def _value(claim: Claim):
    if claim.value_decimal is not None:
        return claim.value_decimal
    if claim.value_text is not None:
        return claim.value_text
    if claim.chainage_m is not None:
        return claim.chainage_m
    return None


@register_engine("revision", ("REVISION-CHANGE",))
class RevisionLineageEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        lineage = getattr(ctx, "document_lineage", {}) or {}
        claims = tuple(ctx.claims)
        out: list[Candidate] = []
        # group claims by (entity_key, attribute) across docs
        groups: dict[tuple[str, str], list[Claim]] = defaultdict(list)
        for claim in claims:
            if _value(claim) is None:
                continue
            groups[(claim.entity_key, claim.attribute)].append(claim)
        for _key, items in groups.items():
            for left, right in combinations(items, 2):
                if left.anchor.doc_id == right.anchor.doc_id:
                    continue
                if not (lineage.get(left.anchor.doc_id) and lineage.get(left.anchor.doc_id) == lineage.get(right.anchor.doc_id)):
                    continue
                if _value(left) == _value(right):
                    continue
                out.append(
                    Candidate(
                        rule_id="REVISION-CHANGE",
                        family="REVISION-CHANGE",
                        claim_ids=[left.id, right.id],
                        reason_code="REVISION_CHANGE_BETWEEN_REVISIONS",
                        mode=self.mode,
                    )
                )
        return out


engine = RevisionLineageEngine()
