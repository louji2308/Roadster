"""Defect catalog: coverage, evidence resolution and the hard negatives."""

from __future__ import annotations

from roadster.synth.defects import FAMILIES, HARD_NEGATIVES, INSTANCES
from roadster.synth.package import PackageResult


def _defects(package: PackageResult) -> list[dict]:
    return [record for record in package.manifest["defects"] if not record["must_stay_silent"]]


def _negatives(package: PackageResult) -> list[dict]:
    return [record for record in package.manifest["defects"] if record["must_stay_silent"]]


def test_at_least_twelve_defect_families_injected(package: PackageResult) -> None:
    families = {record["family"] for record in _defects(package)}
    assert len(families) >= 12
    # The families every downstream detector lane depends on must be present.
    assert {"D01", "D02", "D03", "D16"} <= families
    assert families <= set(FAMILIES)


def test_catalog_and_manifest_agree(package: PackageResult) -> None:
    counts = package.manifest["counts"]
    assert counts["defects"] == len(_defects(package))
    assert len(_negatives(package)) == len(HARD_NEGATIVES) == 7
    # The catalog holds both the injected defects and the hard negatives.
    assert len(INSTANCES) == counts["defects"] + counts["hard_negatives"]


def test_expected_verdicts_are_explicit(package: PackageResult) -> None:
    for record in _defects(package):
        assert record["expected_verdict"] in {"CONFLICT", "CONTRADICTION", "INCONCLUSIVE"}
        assert record["expected_severity"] in {"CRITICAL", "MAJOR", "MINOR"}
        assert record["note"]


def test_hard_negatives_stay_silent(package: PackageResult) -> None:
    for record in _negatives(package):
        assert record["must_stay_silent"] is True
        assert record["expected_verdict"] is None
        assert record["expected_severity"] is None
        assert record["anchor_ids"], record["id"]


def test_defect_evidence_resolves_to_real_anchors(package: PackageResult) -> None:
    known = {anchor["id"] for anchor in package.manifest["anchors"]}
    for record in package.manifest["defects"]:
        assert record["anchor_ids"], record["id"]
        missing = [anchor_id for anchor_id in record["anchor_ids"] if anchor_id not in known]
        assert not missing, f"{record['id']} points at unknown anchors {missing}"


def test_anchor_literals_are_ascii(package: PackageResult) -> None:
    """Printed literals must survive PDF text extraction byte for byte."""
    for anchor in package.manifest["anchors"]:
        literal = anchor["literal"]
        assert literal == literal.encode("ascii", "strict").decode("ascii"), anchor["id"]


def test_negative_and_defect_ids_are_unique(package: PackageResult) -> None:
    ids = [record["id"] for record in package.manifest["defects"]]
    assert len(ids) == len(set(ids))
