"""Compliance engine: evaluates rule cards against claims and emits Candidates only.

Severity, verdict and wording are set downstream (policy and Skeptic), never here.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from contracts.models import Candidate, Claim, Mode, RuleCard
from contracts.protocols import RunContext, register_engine

from roadster.pipeline.engines import record_abstention
from roadster.registry.edition import edition_conflicts, editions_in_force, find_citations
from roadster.registry.loader import Binding, LoadedRegistry, load_registry
from roadster.registry.resolver import Resolution, resolve

CODE_LIMIT = "CODE-LIMIT"
EDITION_CITATION = "EDITION-CITE"
REASON_NON_COMPLIANT = "NON_COMPLIANT"
REASON_CONFLICT = "AUTHORITY_CONFLICT"
REASON_EDITION = "INCONSISTENT_EDITION"
ABSTAIN_NO_BID_DATE = "no bid date; edition citation not compared"
ABSTAIN_NO_BID_DATE_LIMIT = "no bid date; limit not compared with a provision in force"


def _breaches(value: Decimal, threshold: Decimal, direction: str) -> bool:
    return value < threshold if direction == "MIN" else value > threshold


@register_engine("compliance", (CODE_LIMIT, EDITION_CITATION))
class ComplianceEngine:
    def __init__(
        self,
        *,
        mode: Mode = Mode.REAL,
        dpr_date: date | None = None,
        registry: LoadedRegistry | None = None,
    ) -> None:
        loaded = registry or load_registry()
        self._mode = mode
        self._dpr_date = dpr_date
        self._cards: tuple[RuleCard, ...] = tuple(c for c in loaded.cards if c.status != "DISABLED")
        self._bindings: dict[str, Binding] = loaded.bindings

    def run(self, ctx: RunContext) -> list[Candidate]:
        return self.run_with_trace(ctx)[0]

    def run_with_trace(self, ctx: RunContext) -> tuple[list[Candidate], list[dict[str, Any]]]:
        on_date = self._dpr_date or ctx.bid_date
        candidates: list[Candidate] = []
        trace: list[dict[str, Any]] = []
        for card in self._cards:
            binding = self._bindings.get(card.id)
            if binding is None:
                continue
            provisions = tuple(p for p in ctx.provisions if p.id in card.provision_ids)
            for claim in ctx.claims:
                if claim.attribute != binding.claim_attribute or claim.value_decimal is None:
                    continue
                if on_date is None:
                    # Abstain on the record: no bid date means no provision can be chosen (AGENTS 2.6).
                    record_abstention(card.id, ABSTAIN_NO_BID_DATE_LIMIT, [claim.id])
                    continue
                resolution = resolve(
                    provisions,
                    parameter=card.parameter,
                    scope=binding.scope,
                    dpr_date=on_date,
                    bid_date=ctx.bid_date,
                )
                breaches = {
                    p.id: _breaches(claim.value_decimal, p.threshold, binding.direction)
                    for p in resolution.candidates
                }
                trace.append(
                    {
                        "rule_id": card.id,
                        "claim_id": claim.id,
                        "resolution": resolution.explanation(),
                        "breaches": breaches,
                    }
                )
                reason = _reason(resolution, breaches)
                if reason is not None:
                    candidates.append(self._candidate(card.id, CODE_LIMIT, claim, reason))
        candidates.extend(self._edition_candidates(ctx, trace))
        return candidates, trace

    def _candidate(self, rule_id: str, family: str, claim: Claim, reason: str) -> Candidate:
        return Candidate(
            rule_id=rule_id,
            family=family,
            claim_ids=[claim.id],
            reason_code=reason,
            mode=self._mode,
        )

    def _edition_candidates(self, ctx: RunContext, trace: list[dict[str, Any]]) -> list[Candidate]:
        in_force = {} if ctx.bid_date is None else editions_in_force(ctx.provisions, ctx.bid_date)
        years = {key: year for key, (_, year) in in_force.items()}
        out: list[Candidate] = []
        for claim in ctx.claims:
            if not claim.value_text:
                continue
            citations = find_citations(claim.value_text)
            if ctx.bid_date is None:
                if citations:
                    record_abstention(EDITION_CITATION, ABSTAIN_NO_BID_DATE, [claim.id])
                continue
            for conflict in edition_conflicts(citations, years):
                if conflict.applicable_year is None:
                    missing = ", ".join(str(year) for year in conflict.years)
                    record_abstention(
                        EDITION_CITATION,
                        f"no provision in force for {conflict.key} in {missing}",
                        [claim.id],
                    )
                    continue
                provision = in_force[conflict.key][0]
                card = next((c for c in self._cards if provision.id in c.provision_ids), None)
                if card is None:
                    continue
                trace.append(
                    {
                        "rule_id": card.id,
                        "claim_id": claim.id,
                        "edition_key": conflict.key,
                        "cited_years": list(conflict.years),
                        "registry_year": conflict.applicable_year,
                    }
                )
                out.append(self._candidate(card.id, EDITION_CITATION, claim, REASON_EDITION))
        return out


def _reason(resolution: Resolution, breaches: dict[str, bool]) -> str | None:
    if not resolution.candidates:
        return None
    if resolution.winner is not None and not resolution.authority_conflict:
        return REASON_NON_COMPLIANT if breaches[resolution.winner.id] else None
    flags = set(breaches.values())
    if flags == {True}:
        return REASON_NON_COMPLIANT
    if flags == {False}:
        return None
    return REASON_CONFLICT
