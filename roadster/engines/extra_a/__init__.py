"""Independent cross-document checks; candidate generation only."""

import re
from itertools import combinations

from contracts.models import Basis, Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.engines.chainage_checks import project_limits

_EDITION = re.compile(r"^\s*(.*?)\s*[-\u2013]\s*(\d{4})\s*$")


def _candidate(rule: str, left: Claim, right: Claim, mode: Mode) -> Candidate:
    return Candidate(
        rule_id=rule,
        family="chainage_checks" if rule == "CHAINAGE-LIMITS" else "extra_a",
        claim_ids=[left.id, right.id],
        reason_code=rule,
        mode=mode,
    )


@register_engine("extra_a", ("extra_a",))
class ExtraA:
    def run(self, ctx: RunContext) -> list[Candidate]:
        claims = tuple(ctx.claims)
        mode = getattr(ctx, "mode", Mode.SYNTHETIC)
        result = []
        limits = project_limits(claims)
        if limits:
            span, source = limits
            for claim in claims:
                if (
                    claim.attribute == "chainage"
                    and claim.basis is Basis.DESIGN
                    and claim.chainage_m is not None
                    and not span.start_m <= claim.chainage_m <= span.end_m
                ):
                    result.append(_candidate("CHAINAGE-LIMITS", claim, source, mode))

        counts = [
            c for c in claims if c.attribute == "structure_count" and c.value_decimal is not None
        ]
        for left, right in combinations(counts, 2):
            if (
                left.anchor.doc_id != right.anchor.doc_id
                and left.value_decimal != right.value_decimal
            ):
                result.append(_candidate("COUNT-MISMATCH", left, right, mode))

        citations = [c for c in claims if c.attribute == "edition_citation" and c.value_text]
        for left, right in combinations(citations, 2):
            a = _EDITION.fullmatch(left.value_text or "")
            b = _EDITION.fullmatch(right.value_text or "")
            if (
                left.anchor.doc_id != right.anchor.doc_id
                and a
                and b
                and re.sub(r"\s+", "", a[1]).casefold() == re.sub(r"\s+", "", b[1]).casefold()
                and a[2] != b[2]
            ):
                result.append(_candidate("EDITION-CITATION", left, right, mode))
        return result


engine = ExtraA()
