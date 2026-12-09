"""Wording check: every number and rule-ID-like token in a finding's text must come from its locked payload."""

from __future__ import annotations

import re
from collections.abc import Mapping

from roadster.scribe import ScribeRejected, value_tokens

_RULE_ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b")


def _identifiers(text: str) -> set[str]:
    return value_tokens(text) | set(_RULE_ID.findall(text))


def offending_tokens(text: str, payload: Mapping[str, str]) -> list[str]:
    """Numbers, page references and rule IDs in ``text`` that the payload does not contain."""
    allowed: set[str] = set()
    for value in payload.values():
        allowed |= _identifiers(value)
    return sorted(_identifiers(text) - allowed)


def check_wording(text: str, payload: Mapping[str, str]) -> str:
    """Return ``text`` when every number and rule ID in it is in the payload; raise otherwise."""
    offenders = offending_tokens(text, payload)
    if offenders:
        raise ScribeRejected(offenders)
    return text
