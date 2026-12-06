"""Explicit empty states for unreadable or absent cells (AGENTS §2.2).

A blank table cell is not zero and it is not "not applicable". Roadster records which
of those it means, because the difference changes what an officer can conclude. When a
token cannot be classified the function returns ``None`` and the caller keeps the raw
text — abstention beats a guess.
"""

from __future__ import annotations

import re

from contracts.models import EmptyState

# Tokens that state "there is deliberately nothing here" (a nil item).
_NIL = frozenset(
    {
        "-",
        "--",
        "---",
        "\u2014",
        "\u2013",
        "nil",
        "none",
        "null",
        "not applicable",
        "not appliable",
        "n.a.",
        "n.a",
        "n/a",
    }
)
# Tokens that state the document should have carried a value but did not.
_MISSING = frozenset(
    {
        "missing",
        "not available",
        "not found",
        "not given",
        "not provided",
        "not mentioned",
        "blank",
        "to be provided",
        "tbp",
        "tba",
    }
)
# Tokens that state a value exists but could not be read.
_UNREADABLE = frozenset(
    {
        "illegible",
        "unreadable",
        "not legible",
        "???",
        "??",
        "#",
        "#value!",
        "#ref!",
        "garbled",
        "scan cut",
        "image only",
    }
)
# Tokens that state material was not submitted at all.
_NOT_SUPPLIED = frozenset(
    {
        "not supplied",
        "not submitted",
        "not enclosed",
        "not attached",
        "not part of dpr",
    }
)

_STATE_BY_TOKEN: dict[str, EmptyState] = {
    **dict.fromkeys(_NIL, EmptyState.NIL),
    **dict.fromkeys(_MISSING, EmptyState.MISSING),
    **dict.fromkeys(_UNREADABLE, EmptyState.UNREADABLE),
    **dict.fromkeys(_NOT_SUPPLIED, EmptyState.NOT_SUPPLIED),
}

_SPACES = re.compile(r"\s+")


def normalise_token(raw: str) -> str:
    """Casefold, collapse whitespace and drop trailing punctuation for lookup."""

    text = _SPACES.sub(" ", raw).strip().casefold()
    return text.rstrip(" .,;:")


def classify_empty(raw: str) -> EmptyState | None:
    """Return the explicit empty state a token declares, or ``None`` if it declares none."""

    return _STATE_BY_TOKEN.get(normalise_token(raw))


def is_blank(raw: str) -> bool:
    """True for cells that carry no characters at all (not an explicit token)."""

    return not raw.strip()


def empty_state_or_blank(raw: str) -> EmptyState | None:
    """Blank cells are ``MISSING``; explicit tokens keep their declared state."""

    state = classify_empty(raw)
    if state is not None:
        return state
    return EmptyState.MISSING if is_blank(raw) else None
