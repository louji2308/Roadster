"""Find documents that are revisions of one document, from their file names (P10-07, U-5-03).

Two readable files are revisions of one document only when all of this holds: they have the same
type (never OTHER), their names are equal once the revision marker is removed, at least one name
carries an explicit marker (`rev 2`, `revision B`, `v3`, `r1`), and no two members share a marker.
A name with no marker is the base revision, and only one base is allowed. Anything looser (two
copies named alike, or a "(1)" suffix) is not lineage: it stays separate and its differences are
still reported as inconsistencies.

The result is a machine inference from names, so it is recorded in the run manifest and shown as
such. A wrong grouping can only turn an inconsistency into a REVISION-CHANGE candidate, which the
officer still sees.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from hashlib import sha256
from pathlib import PurePosixPath

_MARKERS = (
    re.compile(r"\b(?:rev|revision)\s*([0-9]+|[a-z])\b"),
    re.compile(r"\bv(?:ersion)?\s*([0-9]+)\b"),
    re.compile(r"\br\s*([0-9]+)\b"),
)


def _normal(relative: str) -> str:
    stem = PurePosixPath(relative).stem.lower()
    return re.sub(r"[^a-z0-9]+", " ", stem).strip()


def revision_marker(relative: str) -> tuple[str, str | None]:
    """(name without its revision marker, the marker or None) for one file name."""
    name = _normal(relative)
    for pattern in _MARKERS:
        match = pattern.search(name)
        if match:
            base = f"{name[: match.start()]} {name[match.end() :]}"
            return re.sub(r"\s+", " ", base).strip(), match.group(1)
    return name, None


def lineage_groups(items: Iterable[tuple[str, str, str]]) -> dict[str, str]:
    """Map document id to a lineage id for documents that are revisions of one another.

    `items` are (document id, relative path, document type). Documents outside any lineage are
    absent from the result.
    """
    groups: dict[tuple[str, str], list[tuple[str, str | None]]] = defaultdict(list)
    for doc_id, relative, doc_type in items:
        if doc_type == "OTHER":
            continue
        base, marker = revision_marker(relative)
        if base:
            groups[(base, doc_type)].append((doc_id, marker))
    lineage: dict[str, str] = {}
    for (base, doc_type), members in sorted(groups.items()):
        markers = [marker for _, marker in members]
        if len(members) < 2 or all(marker is None for marker in markers):
            continue
        if len(set(markers)) != len(markers):
            continue  # two files share a marker (or two bases): not a revision series
        identifier = "lin-" + sha256(f"{base}|{doc_type}".encode()).hexdigest()[:10]
        for doc_id, _ in members:
            lineage[doc_id] = identifier
    return lineage
