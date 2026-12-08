"""Regression checks for the seeded BOQ and report discrepancies.

The expectations come from the seed's own plan, never from a hard-coded value: the seed is
supposed to move which entity carries a defect and which numbers it uses.
"""

from __future__ import annotations

from decimal import Decimal

from roadster.synth.model import build_truth
from roadster.synth.package import PackageResult


def test_boq_seed_values_and_subtotal(package: PackageResult) -> None:
    plan = build_truth(7).plan
    anchors = package.manifest["anchors"]

    def value(key: str, attribute: str) -> Decimal:
        anchor = next(a for a in anchors if a["entity_key"] == key and a["attribute"] == attribute)
        return Decimal(str(anchor["value_decimal"]))

    assert value("WMM-01#1", "boq_width") == plan.boq_width_m
    assert value("WMM-01#1", "boq_quantity") == plan.boq_area_quantity
    # The billed area must not equal length x width (D14).
    assert plan.boq_area_quantity != plan.boq_length_m * plan.boq_width_m
    keys: tuple[str, ...] = (
        "EW-01#1",
        "GSB-01#1",
        "WMM-01#1",
        "RCC-M30#1",
        "RCC-M30#2",
        "WMM-01#2",
    )
    if plan.boq_duplicate_item != "RCC-M30":
        keys = tuple(key.replace("RCC-M30", plan.boq_duplicate_item) for key in keys)
    amounts = [value(key, "boq_amount") for key in keys]
    subtotal = value("SUB-TOTAL", "boq_amount")
    # The hard-coded subtotal is the component sum plus the seeded delta (D17).
    assert subtotal - sum(amounts) == plan.subtotal_delta


def test_report_bridge_carriageway_anchor_matches_literal(package: PackageResult) -> None:
    plan = build_truth(7).plan
    anchor = next(
        a
        for a in package.manifest["anchors"]
        if a["entity_key"] == plan.width_key
        and a["attribute"] == "carriageway_width"
        and a["literal"] == f"{plan.drifted_carriageway_m:.2f}"
    )
    assert Decimal(str(anchor["value_decimal"])) == plan.drifted_carriageway_m
