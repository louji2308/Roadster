from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from itertools import combinations

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

TOLERANCE_M = Decimal("0.01")


@register_engine("geospatial", ("ALIGNMENT-LENGTH",))
class GeospatialEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        claims = list(ctx.claims)
        alignments = [c for c in claims if c.attribute == "alignment_length_m" and c.value_decimal is not None]
        spans = [c for c in claims if c.attribute == "chainage_span_m" and c.value_decimal is not None]
        out: list[Candidate] = []
        for a in alignments:
            for s in spans:
                if a.anchor.doc_id == s.anchor.doc_id and a.value_decimal is not None and s.value_decimal is not None:
                    if abs(a.value_decimal - s.value_decimal) > TOLERANCE_M:
                        out.append(
                            Candidate(
                                rule_id="ALIGNMENT-LENGTH",
                                family="ALIGNMENT-LENGTH",
                                claim_ids=[a.id, s.id],
                                reason_code="ALIGNMENT_LENGTH_MISMATCH",
                                mode=self.mode,
                            )
                        )
        return out


engine = GeospatialEngine()
