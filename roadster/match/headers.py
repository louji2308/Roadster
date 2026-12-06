"""Map a table's header row onto canonical fields.

Pure function of the header texts and the vocabulary. Columns that do not resolve are
returned as unmapped text so the UI can ask an officer to map them (C3
``UnmappedHeader``) instead of the pipeline inventing a field.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from roadster.match.canonical import CanonicalVocabulary, HeaderMatch, load_vocabulary


@dataclass(frozen=True, slots=True)
class HeaderMapping:
    """Column index → canonical field, plus the headers that stayed unmapped."""

    matches: dict[int, HeaderMatch] = field(default_factory=dict)
    unmapped: tuple[str, ...] = ()

    def names(self) -> dict[str, int]:
        """Canonical field name → column index (first column wins on duplicates)."""

        out: dict[str, int] = {}
        for index in sorted(self.matches):
            name = self.matches[index].field.name
            out.setdefault(name, index)
        return out

    def unit_for(self, name: str) -> str | None:
        index = self.names().get(name)
        return None if index is None else self.matches[index].unit


def map_headers(
    headers: Sequence[str],
    vocabulary: CanonicalVocabulary | None = None,
) -> HeaderMapping:
    """Resolve each header cell; blank cells are neither mapped nor reported."""

    vocab = vocabulary or load_vocabulary()
    matches: dict[int, HeaderMatch] = {}
    unmapped: list[str] = []
    for index, header in enumerate(headers):
        if not str(header).strip():
            continue
        match = vocab.lookup(str(header))
        if match is None:
            unmapped.append(str(header).strip())
        else:
            matches[index] = match
    return HeaderMapping(matches=matches, unmapped=tuple(unmapped))
