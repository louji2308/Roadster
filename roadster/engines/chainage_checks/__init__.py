"""Chainage checks on the claim spine: outside project limits, TCS gaps and overlaps, row order.

Only DESIGN-basis chainages are held to the project limits. EXISTING chainages keep their own
datum (station equation, Annex-I), so they are never flagged here. Emits Candidates only; it
never sets severity (policy/severity.yaml does that).
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from decimal import Decimal

from contracts.models import Basis, Candidate, Claim, Mode, PdfLocation
from contracts.protocols import RunContext, register_engine

from roadster.ledger.chainage import Span, read_span

FAMILY = "chainage_checks"
RULE_LIMITS = "CHAIN-OUTSIDE-LIMITS"
RULE_GAP = "CHAIN-SPAN-GAP"
RULE_OVERLAP = "CHAIN-SPAN-OVERLAP"
RULE_REVERSED = "CHAIN-SPAN-REVERSED"
RULE_ORDER = "CHAIN-NON-MONOTONIC"


def project_limits(claims: tuple[Claim, ...]) -> tuple[Span, Claim] | None:
    """The one distinct project chainage span, or None when absent or contradicted."""

    found: dict[tuple[Decimal, Decimal], Claim] = {}
    for claim in claims:
        if claim.attribute != "chainage_limits" or claim.value_text is None:
            continue
        span = read_span(claim.value_text)
        if isinstance(span, Span):
            found.setdefault((span.start_m, span.end_m), claim)
    if len(found) != 1:
        return None
    (start, end), claim = next(iter(found.items()))
    return Span(start, end), claim


def _candidate(rule_id: str, claim_ids: list[str], reason: str, mode: Mode) -> Candidate:
    return Candidate(
        rule_id=rule_id,
        family=FAMILY,
        claim_ids=list(dict.fromkeys(claim_ids)),
        reason_code=reason,
        mode=mode,
    )


def _outside_limits(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    limits = project_limits(claims)
    if limits is None:
        return []
    span, limit_claim = limits
    out: list[Candidate] = []
    for claim in claims:
        if claim.attribute != "chainage" or claim.chainage_m is None:
            continue
        if claim.basis is not Basis.DESIGN:
            continue
        if claim.chainage_m < span.start_m or claim.chainage_m > span.end_m:
            out.append(
                _candidate(RULE_LIMITS, [claim.id, limit_claim.id], "OUTSIDE PROJECT LIMITS", mode)
            )
    return out


def _spans(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    parts: dict[tuple[str, str], dict[str, Claim]] = defaultdict(dict)
    for claim in claims:
        if claim.attribute in ("tcs_from", "tcs_to") and claim.chainage_m is not None:
            parts[(claim.anchor.doc_id, claim.entity_key)][claim.attribute] = claim
    by_doc: dict[str, list[tuple[Claim, Claim]]] = defaultdict(list)
    for (doc_id, _key), pair in sorted(parts.items()):
        if "tcs_from" in pair and "tcs_to" in pair:
            by_doc[doc_id].append((pair["tcs_from"], pair["tcs_to"]))

    out: list[Candidate] = []
    for doc_id in sorted(by_doc):
        spans = sorted(by_doc[doc_id], key=lambda pair: pair[0].chainage_m or Decimal(0))
        for start, end in spans:
            if (
                start.chainage_m is not None
                and end.chainage_m is not None
                and end.chainage_m < start.chainage_m
            ):
                out.append(
                    _candidate(RULE_REVERSED, [start.id, end.id], "INTERVAL END < START", mode)
                )
        for (_, previous_end), (next_start, _) in itertools.pairwise(spans):
            if previous_end.chainage_m is None or next_start.chainage_m is None:
                continue
            ids = [previous_end.id, next_start.id]
            if next_start.chainage_m > previous_end.chainage_m:
                out.append(_candidate(RULE_GAP, ids, "NO INTERVAL BETWEEN CONSECUTIVE SPANS", mode))
            elif next_start.chainage_m < previous_end.chainage_m:
                out.append(_candidate(RULE_OVERLAP, ids, "CONSECUTIVE SPANS OVERLAP", mode))
    return out


def _row_order(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    rows: dict[tuple[str, int], list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.attribute != "chainage" or claim.entity_type != "STRUCTURE":
            continue
        if claim.chainage_m is None or claim.basis is not Basis.DESIGN:
            continue
        location = claim.anchor.location
        if isinstance(location, PdfLocation):
            rows[(claim.anchor.doc_id, location.page)].append(claim)

    out: list[Candidate] = []
    for group in rows.values():
        ordered = sorted(group, key=lambda c: -c.anchor.location.bbox[3])  # type: ignore[union-attr]
        for previous, current in itertools.pairwise(ordered):
            if previous.chainage_m is None or current.chainage_m is None:
                continue
            if current.chainage_m < previous.chainage_m:
                out.append(
                    _candidate(
                        RULE_ORDER, [previous.id, current.id], "CHAINAGE FALLS DOWN THE TABLE", mode
                    )
                )
    return out


def _mode(ctx: RunContext) -> Mode:
    # RunContext carries no mode yet; default to SYNTHETIC so an unlabelled run is never shown as real.
    return getattr(ctx, "mode", Mode.SYNTHETIC)


@register_engine("chainage_checks", (FAMILY,))
class ChainageChecks:
    def run(self, ctx: RunContext) -> list[Candidate]:
        mode = _mode(ctx)
        claims = tuple(ctx.claims)
        return [
            *_outside_limits(claims, mode),
            *_spans(claims, mode),
            *_row_order(claims, mode),
        ]


engine = ChainageChecks()
