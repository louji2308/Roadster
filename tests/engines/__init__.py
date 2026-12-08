"""Unit tests for the L2A pure helpers: words, 2 dp rounding and governing-schedule resolution."""

from __future__ import annotations

from decimal import Decimal

import pytest
from roadster.engines.arithmetic import q2, words_to_amount
from roadster.engines.precedence import governing_schedule, load_precedence

from tests.engines.conftest import SeedContext


@pytest.mark.parametrize(
    ("text", "amount"),
    [
        ("Rupees Three Crore Fifty Lakh only", Decimal(35_000_000)),
        ("Rupees One Lakh Two Thousand only", Decimal(102_000)),
        ("Rupees Nine Hundred Ninety Nine only", Decimal(999)),
        ("Rupees Twenty Five Crore only", Decimal(250_000_000)),
    ],
)
def test_words_to_amount_indian_system(text: str, amount: Decimal) -> None:
    assert words_to_amount(text) == amount


@pytest.mark.parametrize("text", ["", "Rupees only", "Three Crore paise Fifty"])
def test_words_to_amount_abstains_on_unknown_tokens(text: str) -> None:
    assert words_to_amount(text) is None


def test_q2_rounds_half_up_not_bankers() -> None:
    assert q2(Decimal("2.345")) == Decimal("2.35")
    assert q2(Decimal("2.355")) == Decimal("2.36")
    assert q2(Decimal("12000.004")) == Decimal("12000.00")


def _claim(seed0: SeedContext, doc: str, key: str, attribute: str):  # type: ignore[no-untyped-def]
    return next(
        c
        for c in seed0.claims
        if c.anchor.doc_id == doc and c.entity_key == key and c.attribute == attribute
    )


def test_governing_schedule_resolves_schedule_against_report(seed0: SeedContext) -> None:
    registry = load_precedence()
    schedule = _claim(seed0, "SCH_B", "BR-02", "chainage")
    report = _claim(seed0, "REPORT", "BR-02", "chainage")
    assert governing_schedule(schedule, report, seed0.document_types, registry) == "SCHEDULE_B"


def test_governing_schedule_abstains_for_kmz_against_report(seed0: SeedContext) -> None:
    registry = load_precedence()
    kmz = _claim(seed0, "KMZ", "BR-02", "kmz_marker")
    report = _claim(seed0, "REPORT", "BR-02", "chainage")
    assert governing_schedule(kmz, report, seed0.document_types, registry) is None


def test_registry_declares_dpr_stage_prediction() -> None:
    assert load_precedence().prediction_at_dpr_stage is True
