"""Normalisation & matching: header vocabulary, header mapper, entity matcher.

Deterministic, rule-driven and local. No model decides a field, a match or a chainage.
"""

from __future__ import annotations

from roadster.match.canonical import (
    CanonicalField,
    CanonicalVocabulary,
    HeaderMatch,
    VocabularyError,
    load_vocabulary,
)
from roadster.match.headers import HeaderMapping, map_headers

__all__ = [
    "CanonicalField",
    "CanonicalVocabulary",
    "HeaderMapping",
    "HeaderMatch",
    "VocabularyError",
    "load_vocabulary",
    "map_headers",
]
