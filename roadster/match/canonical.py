"""Canonical header vocabulary: load, validate and look up observed headers.

The vocabulary is data (``canonical_fields.yaml``), not code, so a new synonym never
touches a test or a matcher. Loading validates the file: a name that is not snake_case,
an unknown kind, a duplicate synonym or the same synonym bound to two fields is a hard
error — those are the failure modes that silently corrupt extraction downstream.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path

import yaml

from roadster.match.normalise import (
    STOPWORDS,
    drop_stopwords,
    normalise_header,
    split_unit,
    strip_basis,
    tokens,
)

DEFAULT_PATH = Path(__file__).resolve().parent / "canonical_fields.yaml"

KINDS = frozenset({"text", "decimal", "integer", "unit", "chainage", "span", "enum"})

# A typo-tolerant fallback is allowed only above this similarity, and only for headers
# long enough that a near-match is meaningful. Below the threshold the field stays
# unmapped: an officer mapping a column is cheap, a wrong column is not (AGENTS §2.2).
SIMILARITY_THRESHOLD = 0.9
MIN_SIMILARITY_LENGTH = 6


class VocabularyError(ValueError):
    """The canonical field file is malformed or self-contradictory."""


@dataclass(frozen=True, slots=True)
class CanonicalField:
    name: str
    kind: str
    synonyms: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class HeaderMatch:
    """One observed header resolved to a canonical field."""

    observed: str
    field: CanonicalField
    unit: str | None
    normalised: str


class CanonicalVocabulary:
    """Immutable synonym index with deterministic longest-match lookup."""

    def __init__(self, fields: list[CanonicalField], version: int = 0) -> None:
        if not fields:
            raise VocabularyError("vocabulary has no fields")
        self.version = version
        self._fields = tuple(fields)
        self._by_name = {field.name: field for field in self._fields}
        index: dict[str, str] = {}
        for field in self._fields:
            for synonym in field.synonyms:
                key = normalise_header(synonym)
                owner = index.get(key)
                if owner is not None and owner != field.name:
                    raise VocabularyError(
                        f"synonym {synonym!r} maps to both {owner!r} and {field.name!r}"
                    )
                index[key] = field.name
        self._index = index

    @property
    def fields(self) -> tuple[CanonicalField, ...]:
        return self._fields

    @property
    def synonym_count(self) -> int:
        return len(self._index)

    def field(self, name: str) -> CanonicalField:
        try:
            return self._by_name[name]
        except KeyError as exc:
            raise VocabularyError(f"unknown canonical field {name!r}") from exc

    def lookup(self, observed: str) -> HeaderMatch | None:
        """Resolve an observed header, or ``None`` when it stays unmapped."""

        normalised = normalise_header(observed)
        if not normalised:
            return None
        core, unit = split_unit(observed)
        cored = normalise_header(core)

        name = self._index.get(normalised) or self._index.get(cored)
        if name is None:
            # "Design Chainage" names the chainage field with its basis; try without it.
            bare = strip_basis(cored)
            if bare:
                name = self._index.get(bare) or self._by_tokens(tokens(bare))
        if name is None:
            name = self._by_tokens(tokens(cored))
        if name is None:
            name = self._by_similarity(cored)
        if name is None:
            return None
        return HeaderMatch(observed, self.field(name), unit, normalised)

    def _by_similarity(self, observed: str) -> str | None:
        """Typo fallback: the single field above the threshold, else abstain."""

        if len(observed) < MIN_SIMILARITY_LENGTH:
            return None
        best = 0.0
        winners: set[str] = set()
        for key, name in self._index.items():
            if len(key) < MIN_SIMILARITY_LENGTH:
                continue
            score = difflib.SequenceMatcher(None, observed, key).ratio()
            if score < SIMILARITY_THRESHOLD:
                continue
            if score > best:
                best, winners = score, {name}
            elif score == best:
                winners.add(name)
        # Two fields fitting equally well is ambiguity, not a coin toss.
        return winners.pop() if len(winners) == 1 else None

    def _by_tokens(self, observed: tuple[str, ...]) -> str | None:
        candidates: list[tuple[int, str]] = []
        for key, name in self._index.items():
            synonym = tuple(key.split())
            if _covers(synonym, observed):
                candidates.append((len(synonym), name))
        if not candidates:
            return None
        best = max(score for score, _ in candidates)
        winners = {name for score, name in candidates if score == best}
        # Two different fields matching equally well is ambiguity, not a coin toss.
        return winners.pop() if len(winners) == 1 else None


def _covers(synonym: tuple[str, ...], observed: tuple[str, ...]) -> bool:
    """True when every meaningful synonym token appears in the observed header.

    A synonym made only of stopwords (``as per``) carries no meaning and must never
    match, otherwise it would swallow every header in the sheet.
    """

    required = [token for token in synonym if token not in STOPWORDS]
    if not required:
        return False
    pool = list(drop_stopwords(observed))
    for token in required:
        if token not in pool:
            return False
        pool.remove(token)
    return True


def load_vocabulary(path: Path | None = None) -> CanonicalVocabulary:
    """Read and validate ``canonical_fields.yaml`` (or an explicit path)."""

    source = path or DEFAULT_PATH
    payload = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or "fields" not in payload:
        raise VocabularyError(f"{source.name}: expected a mapping with a 'fields' list")

    version = payload.get("version", 0)
    if not isinstance(version, int):
        raise VocabularyError(f"{source.name}: 'version' must be an integer")

    fields: list[CanonicalField] = []
    seen: set[str] = set()
    for entry in payload["fields"]:
        if not isinstance(entry, dict):
            raise VocabularyError(f"{source.name}: field entry is not a mapping")
        name = entry.get("name")
        kind = entry.get("kind")
        synonyms = entry.get("synonyms")
        if not isinstance(name, str) or not name.isidentifier() or name != name.lower():
            raise VocabularyError(f"{source.name}: bad field name {name!r}")
        if name.startswith("_") or name != name.casefold():
            raise VocabularyError(f"{source.name}: field name {name!r} must be lower snake_case")
        if name in seen:
            raise VocabularyError(f"{source.name}: duplicate field {name!r}")
        if kind not in KINDS:
            raise VocabularyError(f"{source.name}: field {name!r} has unknown kind {kind!r}")
        if not isinstance(synonyms, list) or not synonyms:
            raise VocabularyError(f"{source.name}: field {name!r} needs a non-empty synonym list")
        if not all(isinstance(item, str) and item.strip() for item in synonyms):
            raise VocabularyError(f"{source.name}: field {name!r} has an empty synonym")
        seen.add(name)
        fields.append(CanonicalField(name=name, kind=str(kind), synonyms=tuple(synonyms)))

    return CanonicalVocabulary(fields, version=version)
