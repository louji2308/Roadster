"""KMZ spacing uses Decimal for chainage, lengths, ratios and offsets (AGENTS 2.2)."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest
from contracts.models import Anchor, Basis, Claim, PdfLocation
from roadster.engines.kmz.engine import (
    TOLERANCE_M,
    KmzSpacingEngine,
    _distance,
    _geodesic_metres,
    _Marker,
    _markers,
    _residuals,
)

LONGITUDE = "77.000"
LATITUDES = [Decimal("28.000") + Decimal("0.001") * index for index in range(5)]
SCHEDULE = ["0", "111.195", "222.390", "333.585", "444.780"]


def _anchor() -> Anchor:
    return Anchor(
        doc_id="SYN-DOC-A",
        revision="SYN-REV-1",
        location=PdfLocation(page=1, bbox=(0.0, 0.0, 10.0, 10.0)),
        extractor="ext-a",
        confidence=1.0,
    )


def _claims(chainages: list[str]) -> list[Claim]:
    claims: list[Claim] = []
    for index, (latitude, chainage) in enumerate(zip(LATITUDES, chainages, strict=True)):
        key = f"S{index}"
        claims.append(
            Claim(
                id=f"{key}-placemark",
                entity_type="kmz_placemark",
                entity_key=key,
                attribute="coordinates",
                literal=f"{LONGITUDE},{latitude}",
                value_text=f"{LONGITUDE},{latitude}",
                basis=Basis.EXISTING,
                anchor=_anchor(),
            )
        )
        claims.append(
            Claim(
                id=f"{key}-chainage",
                entity_type="structure_chainage",
                entity_key=key,
                attribute="chainage",
                literal=chainage,
                value_decimal=Decimal(chainage),
                basis=Basis.EXISTING,
                anchor=_anchor(),
            )
        )
    return claims


def test_geodesic_helper_matches_known_short_distance() -> None:
    metres = _geodesic_metres(Decimal("0"), Decimal("77"), Decimal("0.001"), Decimal("77"))
    assert metres == pytest.approx(111.2, abs=0.05)


def test_distance_is_decimal_rounded_to_mm() -> None:
    a = _Marker("a", Decimal("0"), Decimal("77"), Decimal("28.000"))
    b = _Marker("b", Decimal("111.195"), Decimal("77"), Decimal("28.001"))
    step = _distance(a, b)
    assert isinstance(step, Decimal)
    assert step == Decimal("111.195")


def test_marker_fields_are_decimal() -> None:
    markers = _markers(_claims(SCHEDULE))
    assert len(markers) == len(SCHEDULE)
    for marker in markers:
        assert isinstance(marker.chainage, Decimal)
        assert isinstance(marker.lon, Decimal)
        assert isinstance(marker.lat, Decimal)


def test_spacing_comparison_inputs_are_decimal() -> None:
    chainages = ["0", "111.195", "272.390", "333.585", "444.780"]
    residuals = _residuals(_markers(_claims(chainages)))
    assert residuals is not None
    assert isinstance(TOLERANCE_M, Decimal)
    assert all(isinstance(residual, Decimal) for residual in residuals)
    assert abs(residuals[2]) > TOLERANCE_M
    assert all(
        abs(residual) <= TOLERANCE_M for index, residual in enumerate(residuals) if index != 2
    )


def test_engine_flags_only_the_displaced_marker() -> None:
    claims = _claims(["0", "111.195", "272.390", "333.585", "444.780"])
    candidates = KmzSpacingEngine().run(SimpleNamespace(claims=tuple(claims)))
    assert [candidate.rule_id for candidate in candidates] == ["KMZ-SPACING"]
    assert candidates[0].claim_ids == ["S2-placemark"]


def test_engine_is_silent_when_spacing_matches_schedule() -> None:
    candidates = KmzSpacingEngine().run(SimpleNamespace(claims=tuple(_claims(SCHEDULE))))
    assert candidates == []
