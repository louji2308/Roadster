"""KMZ chainage spacing: marker positions against scheduled chainages.

Marker spacing is measured on the sphere-free local plane (equirectangular metres). The
unknown scale between map distance and chainage is calibrated from the data as the median
ratio over consecutive pairs, so the engine never assumes a projection. Each marker's
residual is measured against the median offset. Residuals above 10 m are Advisory-class
candidates. Chainage, lengths, ratios and offsets are Decimal throughout; only the geometric
helper works outside Decimal, and candidates reference claim IDs only.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Context, Decimal, InvalidOperation
from statistics import median

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

PLACEMARK = "kmz_placemark"
STRUCTURE = "structure_chainage"
TOLERANCE_M = Decimal("10")
MIN_MARKERS = 3
EARTH_RADIUS_M = 6371000.0
MILLIMETRE = Decimal("0.001")
ARITHMETIC = Context(prec=28, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class _Marker:
    claim_id: str
    chainage: Decimal
    lon: Decimal
    lat: Decimal


def _lon_lat(text: str) -> tuple[Decimal, Decimal] | None:
    parts = text.split(",")
    if len(parts) < 2:
        return None
    try:
        lon, lat = Decimal(parts[0]), Decimal(parts[1])
    except InvalidOperation:
        return None
    if not (lon.is_finite() and lat.is_finite()):
        return None
    return lon, lat


def _geodesic_metres(lat1: Decimal, lon1: Decimal, lat2: Decimal, lon2: Decimal) -> float:
    """Geometric distance only, never a quantity or chainage.

    Equirectangular approximation on a sphere of EARTH_RADIUS_M. Inputs are decimal degrees.
    """
    lat = math.radians(float((lat1 + lat2) / 2))
    dx = math.radians(float(lon2 - lon1)) * math.cos(lat) * EARTH_RADIUS_M
    dy = math.radians(float(lat2 - lat1)) * EARTH_RADIUS_M
    return math.hypot(dx, dy)


def _distance(a: _Marker, b: _Marker) -> Decimal:
    metres = _geodesic_metres(a.lat, a.lon, b.lat, b.lon)
    return Decimal(str(round(metres, 3)))


def _markers(claims: list[Claim]) -> list[_Marker]:
    schedule: dict[str, Claim] = {}
    for claim in claims:
        if claim.entity_type == STRUCTURE and claim.value_decimal is not None:
            schedule.setdefault(claim.entity_key, claim)
    out: list[_Marker] = []
    for claim in claims:
        if claim.entity_type != PLACEMARK or claim.value_text is None:
            continue
        reference = schedule.get(claim.entity_key)
        coordinates = _lon_lat(claim.value_text)
        if reference is None or reference.value_decimal is None or coordinates is None:
            continue
        out.append(
            _Marker(
                claim_id=claim.id,
                chainage=reference.value_decimal,
                lon=coordinates[0],
                lat=coordinates[1],
            )
        )
    return sorted(out, key=lambda marker: marker.chainage)


def _residuals(markers: list[_Marker]) -> list[Decimal] | None:
    pairs = list(itertools.pairwise(markers))
    steps = [_distance(a, b) for a, b in pairs]
    ratios = [
        ARITHMETIC.divide(step, b.chainage - a.chainage)
        for step, (a, b) in zip(steps, pairs, strict=True)
        if b.chainage > a.chainage and step > 0
    ]
    if not ratios:
        return None
    scale = median(ratios)
    offsets = []
    travelled = Decimal(0)
    for index, marker in enumerate(markers):
        if index:
            travelled += steps[index - 1]
        offset = ARITHMETIC.divide(travelled, scale) - marker.chainage
        offsets.append(offset.quantize(MILLIMETRE, rounding=ROUND_HALF_UP))
    base = median(offsets)
    return [offset - base for offset in offsets]


@register_engine("sample_aware.kmz", ("KMZ-SPACING",))
class KmzSpacingEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        markers = _markers(list(ctx.claims))
        if len(markers) < MIN_MARKERS:
            return []
        residuals = _residuals(markers)
        if residuals is None:
            return []
        out: list[Candidate] = []
        for marker, residual in zip(markers, residuals, strict=True):
            if abs(residual) > TOLERANCE_M:
                out.append(
                    Candidate(
                        rule_id="KMZ-SPACING",
                        family="KMZ-SPACING",
                        claim_ids=[marker.claim_id],
                        reason_code="KMZ_SPACING_OFFSET",
                        mode=self.mode,
                    )
                )
        return out


engine = KmzSpacingEngine()
