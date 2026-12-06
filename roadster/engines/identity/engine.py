"""Project identity (D15): project-code consensus across documents, outlier documents.

Reference code = strict majority among schedule documents that state a code; when no
schedule states one, strict majority among all documents that state one. No strict
majority means no reference, so nothing is emitted (abstain, AGENTS 2.2).
"""

from __future__ import annotations

from collections import Counter

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

ENTITY_TYPE = "project_identity"
SCHEDULE_PREFIX = "SCHEDULE"
MIN_DOCUMENTS = 2


def _majority(claims: list[Claim], minimum: int) -> str | None:
    if len(claims) < minimum:
        return None
    code, votes = Counter(c.value_text for c in claims).most_common(1)[0]
    return code if votes * 2 > len(claims) else None


@register_engine("sample_aware.identity", ("D15",))
class ProjectIdentityEngine:
    def __init__(self, mode: Mode = Mode.SYNTHETIC) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        by_doc: dict[str, Claim] = {}
        for claim in ctx.claims:
            if claim.entity_type == ENTITY_TYPE and claim.attribute == "project_code":
                by_doc.setdefault(claim.anchor.doc_id, claim)
        stated = list(by_doc.values())
        schedules = [c for c in stated if str(c.entity_key).startswith(SCHEDULE_PREFIX)]
        reference = _majority(schedules, minimum=1) or _majority(stated, minimum=MIN_DOCUMENTS)
        if reference is None:
            return []
        anchor_claim = next(c for c in stated if c.value_text == reference)
        return [
            Candidate(
                rule_id="D15-IDENTITY",
                family="D15",
                claim_ids=[claim.id, anchor_claim.id],
                reason_code="PROJECT_CODE_OUTLIER",
                mode=self.mode,
            )
            for claim in stated
            if claim.value_text != reference
        ]


engine = ProjectIdentityEngine()
