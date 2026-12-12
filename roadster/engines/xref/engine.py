from __future__ import annotations

import re

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

_TARGET_ATTRS = {"table_caption", "drawing_number", "section_heading", "schedule_caption"}
_REF_RE = re.compile(
    r"(?P<kind>Table|Drawing|Annexure|Schedule|Clause|Chapter|Figure)\s*(?:No\.?\s*)?(?P<num>[A-Za-z0-9][A-Za-z0-9.\-]*)",
    re.IGNORECASE,
)


def _targets(claims: list[Claim]) -> set[str]:
    out: set[str] = set()
    for claim in claims:
        if claim.attribute in _TARGET_ATTRS and claim.value_text:
            out.add(claim.value_text.strip().casefold())
    return out


@register_engine("xref", ("XREF-DANGLING",))
class XrefEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        claims = list(ctx.claims)
        targets = _targets(claims)
        out: list[Candidate] = []
        for claim in claims:
            if claim.attribute != "cross_reference" or not claim.value_text:
                continue
            match = _REF_RE.search(claim.value_text)
            if not match:
                continue
            target = f"{match.group('kind').title()} {match.group('num')}".strip().casefold()
            if target in targets:
                continue
            out.append(
                Candidate(
                    rule_id="XREF-DANGLING",
                    family="XREF-DANGLING",
                    claim_ids=[claim.id],
                    reason_code=f"XREF_DANGLING:{match.group('kind').title()} {match.group('num')}",
                    mode=self.mode,
                )
            )
        return out


engine = XrefEngine()
