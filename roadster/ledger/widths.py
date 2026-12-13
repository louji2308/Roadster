"""Compare width measurements only when their definitions are compatible."""

import re

from contracts.models import Claim

_NAMED_WIDTHS = {
    "deck_width_m": "deck",
    "carriageway_width_m": "carriageway",
    "lane_width_m": "lane",
    "shoulder_width_m": "shoulder",
}
_LABELS = re.compile(
    r"\b(?:(deck|carriageway|lane|shoulder)\s+width|width\s+of\s+(?:the\s+)?"
    r"(deck|carriageway|lane|shoulder))\b",
    re.IGNORECASE,
)


def _definition(claim: Claim) -> str | None:
    if claim.attribute != "width_m":
        return _NAMED_WIDTHS.get(claim.attribute)
    # Older ledgers can carry a qualified source literal under the generic field.
    label = _LABELS.search(claim.literal)
    return (label[1] or label[2]).casefold() if label else None


def width_abstention(left: Claim, right: Claim) -> str | None:
    if left.attribute not in _NAMED_WIDTHS and left.attribute != "width_m":
        return None
    first, second = _definition(left), _definition(right)
    if first == second:
        return None
    if first is None or second is None:
        return "width comparison unresolved: only one source specifies what was measured"
    return "width comparison unresolved: the source values measure different widths"
