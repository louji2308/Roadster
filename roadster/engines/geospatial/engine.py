from __future__ import annotations

from decimal import Decimal

from contracts.models import Candidate, Mode
from contracts.protocols import RunContext, register_engine

from roadster.pipeline.engines import record_abstention

RULE = "ALIGNMENT-LENGTH"
TOLERANCE_M = Decimal("0.01")


@register_engine("geospatial", (RULE,))
class GeospatialEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        alignments = [c for c in ctx.claims if c.attribute == "alignment_length_m"]
        spans = [c for c in ctx.claims if c.attribute == "chainage_span_m"]
        if not alignments and not spans:
            return []
        span_values = {(span.entity_key, span.value_decimal): span for span in spans}
        indexed = (*alignments, *spans)
        if len(alignments) != 1 or len(span_values) != 1:
            record_abstention(
                RULE, "comparison needs one declared design alignment and one distinct project chainage span",
                (claim.id for claim in indexed),
            )
            return []
        alignment = alignments[0]
        span = next(iter(span_values.values()))
        if alignment.value_decimal is None or span.value_decimal is None:
            record_abstention(
                RULE, "design alignment or project chainage span is unreadable", (alignment.id, span.id)
            )
            return []
        if abs(alignment.value_decimal - span.value_decimal) <= TOLERANCE_M:
            return []
        return [
            Candidate(
                rule_id=RULE, family=RULE, claim_ids=[alignment.id, span.id],
                reason_code="ALIGNMENT_LENGTH_MISMATCH", mode=self.mode,
            )
        ]


engine = GeospatialEngine()
