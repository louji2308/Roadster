"""Recognised source units and exact conversions for cross-document comparisons."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from contracts.models import Claim

from roadster.ledger.keys import LOCAL_ROW_ATTRIBUTES, is_document_local


class Unit(NamedTuple):
    canonical: str
    factor: Decimal


_UNITS: dict[str, Unit] = {}
for _canonical, _factor, _labels in (
    ("m", "1", ("m", "metre", "metres", "meter", "meters", "rmt")),
    ("m", "1000", ("km", "kilometre", "kilometres", "kilometer", "kilometers")),
    ("m", "0.01", ("cm",)),
    ("m", "0.001", ("mm",)),
    ("m²", "1", ("sqm", "sq.m", "m²", "m2", "m^2")),
    ("m³", "1", ("cum", "cu.m", "m³", "m3", "m^3")),
    ("m³", "0.001", ("l", "litre", "litres", "liter", "liters")),
    ("kg", "1", ("kg", "kilogram", "kilograms")),
    ("kg", "1000", ("t", "tonne", "tonnes")),
    ("%", "1", ("%", "percent", "percentage")),
    ("count", "1", ("no", "nos", "count")),
    ("lump sum", "1", ("ls", "lump sum")),
):
    _UNITS.update(dict.fromkeys(_labels, Unit(_canonical, Decimal(_factor))))


def unit_key(unit: str | None) -> str:
    return " ".join((unit or "").strip().rstrip(".,;").casefold().split())


def source_unit(claim: Claim) -> Unit | None:
    return _UNITS.get(unit_key(claim.unit))


def unit_input(claim: Claim) -> bool:
    return (
        claim.empty_state is None
        and (claim.value_decimal is not None or claim.chainage_m is not None)
        and claim.attribute not in LOCAL_ROW_ATTRIBUTES
        and not is_document_local(claim.entity_key)
        and bool(unit_key(claim.unit))
    )


def canonical_quantity(claim: Claim, unit: Unit) -> Decimal | None:
    if claim.chainage_m is not None:
        # The chainage parser already returned metres, even if the source header says km.
        value = claim.chainage_m if unit.canonical == "m" else None
    else:
        value = None if claim.value_decimal is None else claim.value_decimal * unit.factor
    if value is None:
        return None
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def comparable_quantities(left: Claim, right: Claim) -> tuple[Decimal, Decimal] | None:
    a, b = source_unit(left), source_unit(right)
    if a is None or b is None or a.canonical != b.canonical:
        return None
    va, vb = canonical_quantity(left, a), canonical_quantity(right, b)
    return (va, vb) if va is not None and vb is not None else None


def values_differ(left: Claim, right: Claim, value_a: object, value_b: object) -> bool:
    """Handle source scale differences before comparing two readings of the same attribute."""
    if left.attribute != right.attribute or not (unit_input(left) and unit_input(right)):
        return value_a != value_b
    if unit_key(left.unit) == unit_key(right.unit):
        return value_a != value_b
    a = source_unit(left)
    if a is not None and a == source_unit(right):
        return value_a != value_b
    values = comparable_quantities(left, right)
    # The unit engine handles incompatible or unrecognised labels.
    return values is not None and values[0] != values[1]
