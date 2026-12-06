"""Metamorphic variants of the package.

A variant changes presentation only (chainage notation, header wording, row order) so
every value, and therefore every expected verdict, must stay the same. That property is
what makes the variant useful as a metamorphic test.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TypeVar

from roadster.synth.model import chainage_text

T = TypeVar("T")

CHAINAGE_STYLES = ("km+m", "m")
HEADER_STYLES = ("canonical", "synonym")
TRANSFORMS = ("chainage-metres", "header-synonyms", "reorder")

_SYNONYMS = {
    "Description": "Particulars",
    "Chainage (km+m)": "Location (chainage)",
    "Chainage": "Location",
    "Span arrangement": "Spans (arrangement)",
    "Carriageway (m)": "CW (m)",
    "Deck width (m)": "DW (m)",
    "Existing chainage (km+m)": "Existing location",
    "From (km+m)": "Start",
    "To (km+m)": "End",
}


@dataclass(frozen=True)
class Variant:
    chainage_style: str = "km+m"
    header_style: str = "canonical"
    reorder: bool = False

    def chainage(self, metres: Decimal) -> str:
        if self.chainage_style == "m":
            return f"{metres:.2f}"
        return chainage_text(metres)

    def headers(self, headers: list[str]) -> list[str]:
        if self.header_style == "canonical":
            return list(headers)
        return [_SYNONYMS.get(header, header) for header in headers]

    def order(self, items: list[T]) -> list[T]:
        return list(reversed(items)) if self.reorder else list(items)

    @property
    def label(self) -> str:
        parts = [self.chainage_style, self.header_style]
        if self.reorder:
            parts.append("reversed")
        return "/".join(parts)


CANONICAL = Variant()


def variant_for(name: str) -> Variant:
    """Map a CLI transform name to a variant; unknown names are rejected."""
    if name == "chainage-metres":
        return Variant(chainage_style="m")
    if name == "header-synonyms":
        return Variant(header_style="synonym")
    if name == "reorder":
        return Variant(reorder=True)
    raise ValueError(f"unknown metamorphic transform: {name!r}")


def variant_text(variant: Variant) -> str:
    """A human note written into the variant manifest."""
    return (
        "Metamorphic variant: presentation only. Chainage notation, header wording and row "
        f"order may differ ({variant.label}); every value and expected verdict is unchanged."
    )
