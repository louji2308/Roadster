"""Derivation chain: stated project length against the chainage limits.

The length implied by the limits is ``(end - start) / 1000`` km in ``Decimal``. The stated
value is compared at three decimal places, the precision the source states. Two different
limit pairs in the ledger mean the reference is ambiguous, so nothing is emitted.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.ledger.chainage import order_problem
from roadster.pipeline.engines import record_abstention

LIMIT = "project_limit"
STATED = "stated_length"
KM_PLACES = Decimal("0.001")
METRES_PER_KM = Decimal(1000)


def _limit_pairs(claims: list[Claim]) -> dict[str, dict[str, Claim]]:
    by_doc: dict[str, dict[str, Claim]] = defaultdict(dict)
    for claim in claims:
        if claim.entity_type == LIMIT and claim.value_decimal is not None:
            by_doc[claim.anchor.doc_id].setdefault(claim.attribute, claim)
    return {doc: pair for doc, pair in by_doc.items() if {"start_m", "end_m"} <= pair.keys()}


@register_engine("derivation", ("DERIVATION",))
class DerivationChainEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        pairs = _limit_pairs(list(ctx.claims))
        distinct = {
            (pair["start_m"].value_decimal, pair["end_m"].value_decimal) for pair in pairs.values()
        }
        if len(distinct) != 1:
            # Two limit pairs are two different references: the implied length is ambiguous.
            record_abstention(
                "DERIVATION",
                "more than one pair of chainage limits; the implied length is ambiguous",
                [claim.id for pair in pairs.values() for claim in pair.values()],
            )
            return []
        limits = next(iter(pairs.values()))
        start_claim, end_claim = limits["start_m"], limits["end_m"]
        assert start_claim.value_decimal is not None and end_claim.value_decimal is not None
        problem = order_problem(start_claim.value_decimal, end_claim.value_decimal)
        if problem is not None:
            # A backwards or zero-length range implies no length: say so instead of staying silent.
            record_abstention(
                "DERIVATION",
                f"the chainage limits range {problem}; no length is derived from it",
                [start_claim.id, end_claim.id],
            )
            return []
        implied = ((end_claim.value_decimal - start_claim.value_decimal) / METRES_PER_KM).quantize(
            KM_PLACES, rounding=ROUND_HALF_UP
        )
        out: list[Candidate] = []
        for claim in ctx.claims:
            if claim.entity_type != STATED or claim.value_decimal is None:
                continue
            if claim.value_decimal.quantize(KM_PLACES, rounding=ROUND_HALF_UP) != implied:
                out.append(
                    Candidate(
                        rule_id="DERIVATION",
                        family="DERIVATION",
                        claim_ids=[claim.id, start_claim.id, end_claim.id],
                        reason_code="LENGTH_DERIVATION_MISMATCH",
                        mode=self.mode,
                    )
                )
        return out


engine = DerivationChainEngine()
