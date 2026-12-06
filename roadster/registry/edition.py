"""Edition-citation extraction and inconsistency (Idea §6.3 step 6, defect family D10)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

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
