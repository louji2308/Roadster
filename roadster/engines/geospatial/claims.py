"""Anchored measurements from explicitly labelled KMZ design alignments."""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from hashlib import sha256
from itertools import pairwise

from contracts.models import Anchor, Basis, Claim, EmptyState, SheetLocation

from roadster.engines.kmz.engine import _geodesic_metres
from roadster.extract.kmz import Alignment
from roadster.ledger.confidence import TEXT_WITHOUT_POSITION


def _coordinates(raw: str) -> tuple[Decimal, Decimal]:
    parts = raw.split(",")
    if len(parts) not in (2, 3):
        raise ValueError("expected longitude and latitude")
    longitude, latitude = Decimal(parts[0]), Decimal(parts[1])
    if (
        not (longitude.is_finite() and latitude.is_finite())
        or not (-180 <= longitude <= 180 and -90 <= latitude <= 90)
    ):
        raise ValueError("coordinate is out of range")
    return longitude, latitude


def _length(raw: str) -> Decimal | None:
    try:
        vertices = [_coordinates(token) for token in raw.split()]
    except (ValueError, InvalidOperation):
        return None
    distance = Decimal(0)
    for (lon_a, lat_a), (lon_b, lat_b) in pairwise(vertices):
        if lon_b - lon_a > 180:
            lon_b -= 360
        elif lon_a - lon_b > 180:
            lon_b += 360
        distance += Decimal(str(_geodesic_metres(lat_a, lon_a, lat_b, lon_b)))
    rounded = distance.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return rounded if rounded > 0 else None


def alignment_claims(doc_id: str, revision: str, lines: Iterable[Alignment]) -> list[Claim]:
    out = []
    for line in lines:
        where = SheetLocation(sheet=line.member, cell=f"Placemark {line.element}")
        number = _length(line.coordinates)
        out.append(
            Claim(
                id=sha256(repr((doc_id, revision, where, "alignment_length_m")).encode()).hexdigest(),
                entity_type="alignment",
                entity_key=line.label,
                attribute="alignment_length_m",
                literal=str(number) if number is not None else line.label,
                value_decimal=number,
                unit="m",
                basis=Basis.DESIGN,
                anchor=Anchor(
                    doc_id=doc_id, revision=revision, location=where, extractor="kml",
                    confidence=TEXT_WITHOUT_POSITION,
                ),
                empty_state=EmptyState.UNREADABLE if number is None else None,
                reason="alignment needs one valid continuous line" if number is None else None,
            )
        )
    return out
