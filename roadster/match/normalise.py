"""Header text normalisation shared by the vocabulary and the matcher.

Both the canonical synonyms and the observed headers go through the same function, so a
match never depends on capitalisation, punctuation or a stray unit suffix. Nothing here
decides meaning; that is the vocabulary's job.
"""

from __future__ import annotations

import re

_PUNCT = re.compile(r"[^0-9a-z%]+")
_SPACES = re.compile(r"\s+")

# Generic abbreviations seen in BOQ / DPR tables. Applied to both sides of a match.
EXPANSIONS: dict[str, str] = {
    "qty": "quantity",
    "desc": "description",
    "no": "number",
    "ch": "chainage",
    "chg": "chainage",
    "thk": "thickness",
    "len": "length",
    "uom": "unit",
    "dia": "diameter",
    "rmt": "running metre",
    "sqm": "square metre",
    "cum": "cubic metre",
    "mt": "metric ton",
    "wt": "weight",
    "nos": "number",
    "pct": "percent",
}

# Unit tokens recognised as a suffix rather than part of the field name. Compared
# before abbreviation expansion, because "cum" must stay a unit and not become
# "cubic metre".
UNIT_TOKENS = frozenset(
    {
        "m",
        "km",
        "mm",
        "cm",
        "sqm",
        "cum",
        "mt",
        "kg",
        "tonne",
        "tonnes",
        "nos",
        "rmt",
        "litre",
        "litres",
        "ls",
        "%",
        "percent",
    }
)

# Words that qualify a header without changing which field it is.
STOPWORDS = frozenset({"of", "the", "in", "for", "as", "per", "and", "or", "to", "from", "at"})


# A header often names the basis before the field: "Design Chainage" is a chainage.
# The qualifier is dropped only when the remaining words already name a field.
BASIS_QUALIFIERS = frozenset({"design", "existing", "proposed", "new", "old"})


def strip_basis(text: str) -> str:
    """Drop a leading basis qualifier: ``design chainage`` -> ``chainage``; else ``""``."""

    words = text.split()
    if len(words) > 1 and words[0] in BASIS_QUALIFIERS:
        return " ".join(words[1:])
    return ""


def normalise_header(text: str) -> str:
    """Casefold, strip punctuation, expand known abbreviations, collapse spaces."""

    lowered = text.replace("\u00a0", " ").casefold()
    cleaned = _PUNCT.sub(" ", lowered)
    tokens = [EXPANSIONS.get(token, token) for token in _SPACES.split(cleaned) if token]
    expanded: list[str] = []
    for token in tokens:
        expanded.extend(token.split())
    return " ".join(expanded)


def tokens(text: str) -> tuple[str, ...]:
    normalised = normalise_header(text)
    return tuple(normalised.split()) if normalised else ()


def drop_stopwords(token_list: tuple[str, ...]) -> tuple[str, ...]:
    kept = tuple(token for token in token_list if token not in STOPWORDS)
    return kept or token_list


_PARENTHETICAL = re.compile(r"[\(\[]([^\)\]]*)[\)\]]")


def is_unit_token(text: str) -> bool:
    """True when the raw token is a unit suffix (checked before expansion)."""

    return text.strip().rstrip(".,;").casefold() in UNIT_TOKENS


def split_unit(text: str) -> tuple[str, str | None]:
    """Split ``Quantity (cum)`` into ``("Quantity", "cum")``; leave ``Qty`` alone."""

    match = _PARENTHETICAL.search(text)
    if match:
        candidate = match.group(1).strip()
        if candidate and is_unit_token(candidate):
            return (text[: match.start()] + " " + text[match.end() :]).strip(), candidate

    parts = text.split()
    if len(parts) > 1 and is_unit_token(parts[-1]):
        return " ".join(parts[:-1]), parts[-1]
    return text, None
