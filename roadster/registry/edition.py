"""Edition-citation extraction and inconsistency (Idea §6.3 step 6)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from contracts.models import Provision

_CITATION_RE = re.compile(
    r"\b(IRC|MORTH)\s*:?\s*(SP\s*:?\s*)?(\d{1,4})\s*[-:/\s]\s*((?:19|20)\d{2})\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Citation:
    prefix: str
    special_publication: bool
    number: str
    year: int

    @property
    def key(self) -> str:
        sp = ":SP" if self.special_publication else ""
        return f"{self.prefix}{sp}:{self.number}"


@dataclass(frozen=True)
class EditionConflict:
    key: str
    years: tuple[int, ...]
    applicable_year: int | None


def find_citations(text: str) -> tuple[Citation, ...]:
    return tuple(
        Citation(
            prefix=m.group(1).upper(),
            special_publication=m.group(2) is not None,
            number=m.group(3),
            year=int(m.group(4)),
        )
        for m in _CITATION_RE.finditer(text)
    )


def in_force_on(provision: Provision, on_date: date) -> bool:
    """True when the provision's own dates and applicability window cover ``on_date``."""
    if provision.issue_date > on_date:
        return False
    if provision.effective_from is not None and provision.effective_from > on_date:
        return False
    if provision.effective_to is not None and provision.effective_to < on_date:
        return False
    window = provision.applicability_window_days
    return window is None or on_date <= provision.issue_date + timedelta(days=window)


def editions_in_force(
    provisions: Iterable[Provision], on_date: date
) -> dict[str, tuple[Provision, int]]:
    """Per code key, the latest-issued provision in force on ``on_date`` and its cited year."""
    latest: dict[str, tuple[Provision, int]] = {}
    for provision in provisions:
        if not in_force_on(provision, on_date):
            continue
        for citation in find_citations(provision.citation):
            current = latest.get(citation.key)
            if current is None or provision.issue_date > current[0].issue_date:
                latest[citation.key] = (provision, citation.year)
    return latest


def edition_conflicts(
    citations: Iterable[Citation],
    applicable_years: Mapping[str, int] | None = None,
) -> tuple[EditionConflict, ...]:
    """Flag a code cited with more than one edition, or with an edition other than the applicable one."""
    years_by_key: dict[str, set[int]] = {}
    for citation in citations:
        years_by_key.setdefault(citation.key, set()).add(citation.year)
    conflicts: list[EditionConflict] = []
    for key in sorted(years_by_key):
        years = tuple(sorted(years_by_key[key]))
        applicable = (applicable_years or {}).get(key)
        mismatched = applicable is not None and any(y != applicable for y in years)
        if len(years) > 1 or mismatched:
            conflicts.append(EditionConflict(key=key, years=years, applicable_year=applicable))
    return tuple(conflicts)
