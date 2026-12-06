"""Metamorphic variants change presentation only; values and verdicts must not move."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest
from roadster.synth.package import PackageResult, build_package
from roadster.synth.variant import TRANSFORMS, variant_for
from roadster.synth.verify import verify_package


def _value_multiset(manifest: dict) -> Counter:
    return Counter(
        (
            anchor["doc_id"],
            anchor["entity_key"],
            anchor["attribute"],
            anchor["value_decimal"],
            anchor["chainage_m"],
            anchor["unit"],
            anchor["basis"],
            anchor["empty_state"],
        )
        for anchor in manifest["anchors"]
    )


@pytest.mark.parametrize("transform", TRANSFORMS)
def test_variant_preserves_every_value(
    transform: str, package: PackageResult, tmp_path: Path
) -> None:
    variant = build_package(
        7, tmp_path / transform, variant=variant_for(transform), transform=transform
    )
    assert _value_multiset(variant.manifest) == _value_multiset(package.manifest)
    assert variant.manifest["counts"]["defects"] == package.manifest["counts"]["defects"]
    report = verify_package(variant.root)
    assert report.ok, f"{transform}: " + "; ".join(report.problems)


@pytest.mark.parametrize("transform", TRANSFORMS)
def test_variant_is_labelled(transform: str, tmp_path: Path) -> None:
    variant = build_package(
        7, tmp_path / transform, variant=variant_for(transform), transform=transform
    )
    assert variant.manifest["variant"]["transform"] == transform
    assert "presentation only" in variant.manifest["variant"]["note"]
    assert variant.manifest["variant"]["label"] != "km+m/canonical"


def test_chainage_metres_variant_changes_literals_not_values(
    package: PackageResult, tmp_path: Path
) -> None:
    variant = build_package(
        7, tmp_path / "m", variant=variant_for("chainage-metres"), transform="chainage-metres"
    )
    canonical = package.manifest["anchors"]
    rendered = variant.manifest["anchors"]
    assert len(rendered) == len(canonical)
    changed = 0
    for anchor, original in zip(rendered, canonical, strict=True):
        assert (anchor["doc_id"], anchor["entity_key"], anchor["attribute"]) == (
            original["doc_id"],
            original["entity_key"],
            original["attribute"],
        )
        assert anchor["value_decimal"] == original["value_decimal"]
        assert anchor["chainage_m"] == original["chainage_m"]
        if anchor["literal"] != original["literal"]:
            changed += 1
    assert changed, "the metres variant must actually change some printed chainage"
