"""Project identity: value consensus across documents, outlier documents (P3-11).

Reference value = strict majority among schedule documents that state the attribute; when no
schedule states one, strict majority among all documents that state one. No strict majority
means no reference, so nothing is emitted (abstain, AGENTS 2.2). Compared attributes are the
highway number and the section name; the stated length is collected for the package guard
(:mod:`roadster.pipeline.preflight`) but is not an outlier test because two reports may round a
length differently.
"""

from __future__ import annotations

from collections import Counter

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.engines.identity.claims import CODE, ENTITY_TYPE, SECTION

SCHEDULE_PREFIX = "SCHEDULE"
MIN_DOCUMENTS = 2
REASONS = {CODE: "PROJECT_CODE_OUTLIER", SECTION: "SECTION_NAME_OUTLIER"}


def _majority(claims: list[Claim], minimum: int) -> str | None:
    if len(claims) < minimum:
        return None
    value, votes = Counter(c.value_text for c in claims if c.value_text).most_common(1)[0]
    return value if votes * 2 > len(claims) else None


def document_values(claims: list[Claim], attribute: str) -> dict[str, Claim]:
    """One claim per document for ``attribute``, first mention wins."""

    by_doc: dict[str, Claim] = {}
    for claim in claims:
        if claim.entity_type == ENTITY_TYPE and claim.attribute == attribute:
            by_doc.setdefault(claim.anchor.doc_id, claim)
    return by_doc


@register_engine("identity", ("IDENTITY",))
class ProjectIdentityEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def _outliers(self, claims: list[Claim], attribute: str) -> list[Candidate]:
        stated = list(document_values(claims, attribute).values())
        schedules = [c for c in stated if str(c.entity_key).startswith(SCHEDULE_PREFIX)]
        reference = _majority(schedules, minimum=1) or _majority(stated, minimum=MIN_DOCUMENTS)
        if reference is None:
            return []
        anchor_claim = next(c for c in stated if c.value_text == reference)
        return [
            Candidate(
                rule_id="IDENTITY",
                family="IDENTITY",
                claim_ids=[claim.id, anchor_claim.id],
                reason_code=REASONS[attribute],
                mode=self.mode,
            )
            for claim in stated
            if claim.value_text != reference
        ]

    def run(self, ctx: RunContext) -> list[Candidate]:
        candidates: list[Candidate] = []
        for attribute in (CODE, SECTION):
            candidates.extend(self._outliers(list(ctx.claims), attribute))
        return candidates


engine = ProjectIdentityEngine()
