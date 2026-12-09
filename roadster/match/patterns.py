"""Extraction label patterns: load, validate and look up ``registry/patterns.yaml`` by id.

The patterns are data, not code, so a new cost label or header word is a YAML edit plus a
test, never an extractor change. Loading validates every entry: a duplicate or malformed
id, an unknown mode or a regex that does not compile is a hard error. Asking for an id that
does not exist is also a hard error, never a pattern that silently matches nothing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "registry" / "patterns.yaml"

MODES = frozenset({"fullmatch", "match", "search"})


class PatternError(ValueError):
    """The pattern file is malformed, or a pattern id is unknown."""


@dataclass(frozen=True, slots=True)
class Pattern:
    """One compiled label pattern and how it is applied to a cell's text."""

    id: str
    purpose: str
    mode: str
    regex: re.Pattern[str]

    def test(self, text: str) -> re.Match[str] | None:
        if self.mode == "fullmatch":
            return self.regex.fullmatch(text)
        if self.mode == "match":
            return self.regex.match(text)
        return self.regex.search(text)


def load_patterns(path: Path | None = None) -> dict[str, Pattern]:
    """Read and validate ``patterns.yaml`` (or an explicit path)."""

    source = path or DEFAULT_PATH
    payload = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("patterns"), list):
        raise PatternError(f"{source.name}: expected a mapping with a 'patterns' list")

    patterns: dict[str, Pattern] = {}
    for entry in payload["patterns"]:
        if not isinstance(entry, dict):
            raise PatternError(f"{source.name}: pattern entry is not a mapping")
        pattern_id = entry.get("id")
        purpose = entry.get("purpose")
        text = entry.get("pattern")
        mode = entry.get("mode")
        ignore_case = entry.get("ignore_case", False)
        if not isinstance(pattern_id, str) or not pattern_id.isidentifier():
            raise PatternError(f"{source.name}: bad pattern id {pattern_id!r}")
        if pattern_id != pattern_id.casefold() or pattern_id.startswith("_"):
            raise PatternError(f"{source.name}: pattern id {pattern_id!r} must be lower snake_case")
        if pattern_id in patterns:
            raise PatternError(f"{source.name}: duplicate pattern id {pattern_id!r}")
        if not isinstance(purpose, str) or not purpose.strip():
            raise PatternError(f"{source.name}: pattern {pattern_id!r} needs a purpose")
        if not isinstance(text, str) or not text:
            raise PatternError(f"{source.name}: pattern {pattern_id!r} needs a non-empty regex")
        if mode not in MODES:
            raise PatternError(f"{source.name}: pattern {pattern_id!r} has unknown mode {mode!r}")
        if not isinstance(ignore_case, bool):
            raise PatternError(f"{source.name}: pattern {pattern_id!r} needs a boolean ignore_case")
        try:
            regex = re.compile(text, re.IGNORECASE if ignore_case else 0)
        except re.error as exc:
            raise PatternError(f"{source.name}: pattern {pattern_id!r} does not compile") from exc
        patterns[pattern_id] = Pattern(id=pattern_id, purpose=purpose, mode=mode, regex=regex)
    return patterns


@lru_cache(maxsize=1)
def _default() -> dict[str, Pattern]:
    return load_patterns()


def pattern(pattern_id: str) -> Pattern:
    """The compiled pattern for ``pattern_id``; an unknown id raises rather than matching nothing."""

    try:
        return _default()[pattern_id]
    except KeyError as exc:
        raise PatternError(f"unknown extraction pattern {pattern_id!r}") from exc
