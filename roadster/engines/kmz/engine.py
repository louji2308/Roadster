"""KMZ chainage spacing: marker positions against scheduled chainages.

Marker spacing is measured on the sphere-free local plane (equirectangular metres). The
unknown scale between map distance and chainage is calibrated from the data as the median
ratio over consecutive pairs, so the engine never assumes a projection. Each marker's
residual is measured against the median offset. Residuals above 10 m are Advisory-class
candidates. Geometry and the residual comparison use float internally, and no output
carries a float: candidates reference claim IDs only.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from statistics import median

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

PLACEMARK = "kmz_placemark"
STRUCTURE = "structure_chainage"
TOLERANCE_M = 10.0
MIN_MARKERS = 3
EARTH_RADIUS_M = 6371000.0


@dataclass(frozen=True)
class _Marker:
    claim_id: str
    chainage: float
    lon: float
    lat: float


def _lon_lat(text: str) -> tuple[float, float] | None:
    parts = text.split(",")
    if len(parts) < 2:
        return None
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None


def _distance(a: _Marker, b: _Marker) -> float:
    lat = math.radians((a.lat + b.lat) / 2)
    dx = math.radians(b.lon - a.lon) * math.cos(lat) * EARTH_RADIUS_M
    dy = math.radians(b.lat - a.lat) * EARTH_RADIUS_M
    return math.hypot(dx, dy)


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
                chainage=float(reference.value_decimal),
                lon=coordinates[0],
                lat=coordinates[1],
            )
        )
    return sorted(out, key=lambda marker: marker.chainage)


@register_engine("sample_aware.kmz", ("KMZ-SPACING",))
class KmzSpacingEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        markers = _markers(list(ctx.claims))
        if len(markers) < MIN_MARKERS:
            return []
        pairs = list(itertools.pairwise(markers))
        steps = [_distance(a, b) for a, b in pairs]
        ratios = [
            step / (b.chainage - a.chainage)
            for step, (a, b) in zip(steps, pairs, strict=True)
            if b.chainage > a.chainage and step > 0
        ]
        if not ratios:
            return []
        scale = median(ratios)
        offsets = []
        travelled = 0.0
        for index, marker in enumerate(markers):
            if index:
                travelled += steps[index - 1]
            offsets.append(travelled / scale - marker.chainage)
        base = median(offsets)
        out: list[Candidate] = []
        for marker, offset in zip(markers, offsets, strict=True):
            if abs(offset - base) > TOLERANCE_M:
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
