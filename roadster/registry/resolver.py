"""Edition- and time-aware provision resolver (Idea §6.3 resolution order).

Order: gather candidates for scope and parameter; discard those not in force, not yet
issued, superseded or outside their bid applicability window; a project Schedule
(PROJECT_SCHEDULE) deviation is taken first; otherwise compare the highest-authority
winner with the most recent winner. If the two disagree on threshold, return
AUTHORITY_CONFLICT with both sources. Never pick silently.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from contracts.models import AuthorityLevel, Provision

# Assumed rank of authority levels; Idea §6.3 names the levels but not their order.
# Confirm with the human before any Critical or Major finding relies on it.
AUTHORITY_RANK: dict[AuthorityLevel, int] = {
    AuthorityLevel.STATUTE: 5,
    AuthorityLevel.MORTH_CIRCULAR: 4,
    AuthorityLevel.NHAI_CIRCULAR: 3,
    AuthorityLevel.IRC_CODE: 2,
    AuthorityLevel.PROJECT_SCHEDULE: 1,
}


@dataclass(frozen=True)
class Resolution:
    winner: Provision | None
    candidates: tuple[Provision, ...]
    authority_conflict: bool
    reasons: tuple[str, ...]
    parameter: str
    dpr_date: date
    bid_date: date | None

    def explanation(self) -> dict[str, Any]:
        return {
            "parameter": self.parameter,
            "dpr_date": self.dpr_date.isoformat(),
            "bid_date": self.bid_date.isoformat() if self.bid_date else None,
            "winner": self.winner.id if self.winner else None,
            "authority_conflict": self.authority_conflict,
            "candidates": [_describe(p) for p in self.candidates],
            "reasons": list(self.reasons),
        }


def _describe(p: Provision) -> dict[str, Any]:
    return {
        "id": p.id,
        "authority": p.authority.value,
        "edition": p.edition,
        "issue_date": p.issue_date.isoformat(),
        "threshold": str(p.threshold),
        "unit": p.unit,
        "citation": p.citation,
        "provenance": p.provenance.value,
        "source_url": str(p.source_url) if p.source_url else None,
        "page": p.page,
    }


def _scope_matches(provision_scope: Mapping[str, Any], query: Mapping[str, Any]) -> bool:
    return all(query.get(key) == value for key, value in provision_scope.items())


def _applicable(p: Provision, dpr_date: date, bid_date: date | None) -> tuple[bool, str]:
    if p.issue_date > dpr_date:
        return False, "not yet issued at DPR date"
    if p.effective_from is not None and p.effective_from > dpr_date:
        return False, "not yet in force at DPR date"
    if p.effective_to is not None and p.effective_to < dpr_date:
        return False, "superseded or withdrawn before DPR date"
    window = p.applicability_window_days
    if (
        window is not None
        and bid_date is not None
        and not (p.issue_date <= bid_date <= p.issue_date + timedelta(days=window))
    ):
        return False, "bid date outside applicability window"
    return True, "in force and applicable"


def _top(
    pool: Iterable[Provision], key: Callable[[Provision], tuple[int, int]]
) -> tuple[Provision, ...]:
    items = list(pool)
    best = max(key(p) for p in items)
    return tuple(sorted((p for p in items if key(p) == best), key=lambda p: p.id))


def _thresholds(group: tuple[Provision, ...]) -> int:
    return len({p.threshold for p in group})


def resolve(
    provisions: Iterable[Provision],
    *,
    parameter: str,
    scope: Mapping[str, Any],
    dpr_date: date,
    bid_date: date | None = None,
) -> Resolution:
    reasons: list[str] = []

    def result(winner: Provision | None, pool: tuple[Provision, ...], conflict: bool) -> Resolution:
        return Resolution(
            winner=winner,
            candidates=pool,
            authority_conflict=conflict,
            reasons=tuple(reasons),
            parameter=parameter,
            dpr_date=dpr_date,
            bid_date=bid_date,
        )

    gathered = [
        p for p in provisions if p.parameter == parameter and _scope_matches(p.scope, scope)
    ]
    reasons.append(f"1 gather: {len(gathered)} provision(s) match parameter and scope")

    applicable: list[Provision] = []
    for p in gathered:
        ok, why = _applicable(p, dpr_date, bid_date)
        if ok:
            applicable.append(p)
        else:
            reasons.append(f"2 discard {p.id}: {why}")
    if not applicable:
        reasons.append("2 no provision in force and applicable")
        return result(None, (), False)

    schedule = [p for p in applicable if p.authority is AuthorityLevel.PROJECT_SCHEDULE]
    pool = tuple(sorted(schedule or applicable, key=lambda p: p.id))
    if schedule:
        reasons.append("3 Schedule D deviation applies first; general standards set aside")
    else:
        reasons.append("3 no Schedule D deviation")

    by_authority = _top(pool, lambda p: (AUTHORITY_RANK[p.authority], p.issue_date.toordinal()))
    by_recency = _top(pool, lambda p: (p.issue_date.toordinal(), AUTHORITY_RANK[p.authority]))
    reasons.append(f"4 highest authority, then latest: {', '.join(p.id for p in by_authority)}")
    reasons.append(f"5 latest, then highest authority: {', '.join(p.id for p in by_recency)}")

    if _thresholds(by_authority) > 1 or _thresholds(by_recency) > 1:
        reasons.append("5 deadlock: tied provisions state different thresholds; no order breaks it")
        return result(None, pool, True)

    authority_pick, recency_pick = by_authority[0], by_recency[0]
    if authority_pick.threshold != recency_pick.threshold:
        reasons.append(
            f"5 deadlock: {authority_pick.id} (authority) and {recency_pick.id} (recency) "
            "disagree on threshold"
        )
        return result(None, pool, True)

    reasons.append(f"winner {authority_pick.id}")
    return result(authority_pick, pool, False)
