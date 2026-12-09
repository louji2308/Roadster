"""Interval coverage: gaps, overlaps, length mismatch and duplicate interval IDs.

Works on ``tcs_interval`` claims grouped by row. Tolerance is 0.01 m (two decimal places,
Clause 1.3). Rows without readable chainages are skipped and not treated as gaps.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

ENTITY_TYPE = "tcs_interval"
TOLERANCE_M = Decimal("0.01")


@dataclass(frozen=True)
class _Interval:
    ident: str | None
    start: Claim
    end: Claim
    length: Claim | None

    @property
    def start_m(self) -> Decimal:
        assert self.start.value_decimal is not None
        return self.start.value_decimal

    @property
    def end_m(self) -> Decimal:
        assert self.end.value_decimal is not None
        return self.end.value_decimal


def _intervals(claims: list[Claim]) -> list[_Interval]:
    rows: dict[tuple[str, str], dict[str, Claim]] = defaultdict(dict)
    for claim in claims:
        rows[(claim.anchor.doc_id, claim.entity_key)][claim.attribute] = claim
    out: list[_Interval] = []
    for row in rows.values():
        start = row.get("chainage_from")
        end = row.get("chainage_to")
        if start is None or end is None or start.value_decimal is None or end.value_decimal is None:
            continue
        ident = row.get("interval_id")
        out.append(
            _Interval(
                ident=ident.value_text if ident is not None else None,
                start=start,
                end=end,
                length=row.get("length_m"),
            )
        )
    return sorted(out, key=lambda item: (item.start_m, item.end_m))


@register_engine("sample_aware.interval", ("INTERVAL-GAP",))
class IntervalCoverageEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        claims = [c for c in ctx.claims if c.entity_type == ENTITY_TYPE]
        intervals = _intervals(claims)
        out: list[Candidate] = []
        reach: _Interval | None = None
        for current in intervals:
            if reach is not None:
                if current.start_m > reach.end_m + TOLERANCE_M:
                    out.append(
                        self._candidate(
                            "INTERVAL-GAP", "INTERVAL_GAP", [reach.end.id, current.start.id]
                        )
                    )
                elif current.start_m < reach.end_m - TOLERANCE_M:
                    out.append(
                        self._candidate(
                            "INTERVAL-GAP", "INTERVAL_OVERLAP", [reach.end.id, current.start.id]
                        )
                    )
            if reach is None or current.end_m > reach.end_m:
                reach = current
            if current.length is not None and current.length.value_decimal is not None:
                span = current.end_m - current.start_m
                if abs(current.length.value_decimal - span) > TOLERANCE_M:
                    out.append(
                        self._candidate(
                            "INTERVAL-GAP",
                            "INTERVAL_LENGTH_MISMATCH",
                            [current.length.id, current.start.id, current.end.id],
                        )
                    )
        out.extend(self._duplicate_ids(intervals))
        return out

    def _duplicate_ids(self, intervals: list[_Interval]) -> list[Candidate]:
        by_id: dict[str, list[_Interval]] = defaultdict(list)
        for item in intervals:
            if item.ident:
                by_id[item.ident].append(item)
        return [
            self._candidate("INTERVAL-GAP", "INTERVAL_DUPLICATE_ID", [item.start.id])
            for group in by_id.values()
            if len(group) > 1
            for item in group[1:]
        ]

    def _candidate(self, rule_id: str, reason: str, claim_ids: list[str]) -> Candidate:
        return Candidate(
            rule_id=rule_id,
            family=rule_id,
            claim_ids=claim_ids,
            reason_code=reason,
            mode=self.mode,
        )


engine = IntervalCoverageEngine()
