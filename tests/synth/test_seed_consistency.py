"""Regression checks for the seeded BOQ and bridge discrepancies."""

from decimal import Decimal

from roadster.synth.package import PackageResult


def test_boq_seed_values_and_subtotal(package: PackageResult) -> None:
    anchors = package.manifest["anchors"]

    def value(key: str, attribute: str) -> Decimal:
        anchor = next(
            a for a in anchors
            if a["entity_key"] == key and a["attribute"] == attribute
        )
        return Decimal(str(anchor["value_decimal"]))

    assert value("WMM-01#1", "boq_width") == Decimal("7.50")
    assert value("WMM-01#1", "boq_quantity") == Decimal("9000")
    keys = ("EW-01#1", "GSB-01#1", "WMM-01#1", "RCC-M30#1", "RCC-M30#2", "WMM-01#2")
    amounts = [value(key, "boq_amount") for key in keys]
    subtotal = value("SUB-TOTAL", "boq_amount")
    assert subtotal - sum(amounts) == Decimal("100")
    assert subtotal - sum(amounts[:-1]) == Decimal("100")


def test_report_bridge_carriageway_anchor_matches_literal(package: PackageResult) -> None:
    anchor = next(
        a for a in package.manifest["anchors"]
        if a["entity_key"] == "BR-03"
        and a["attribute"] == "carriageway_width"
        and a["literal"] == "10.50"
    )
    assert Decimal(str(anchor["value_decimal"])) == Decimal(anchor["literal"])
