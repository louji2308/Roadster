"""Manifest shape, schema validity, split boundaries and PDF/XLSX read-back."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from roadster.synth import manifest as M
from roadster.synth.model import split_for_seed
from roadster.synth.package import PackageResult, build_package
from roadster.synth.verify import verify_package

EXPECTED_DOCUMENTS = {
    "SCH_A",
    "SCH_B",
    "SCH_C",
    "SCH_D",
    "TCS",
    "REPORT",
    "BOQ",
    "CURVE",
    "KMZ",
    "SLIDES",
    "DRAWING",
}


def test_manifest_matches_schema(package: PackageResult) -> None:
    M.validate(package.manifest)
    assert package.manifest["schema_version"] == M.SCHEMA_VERSION
    assert package.manifest["mode"] == "SYNTHETIC"
    assert package.manifest["watermark"] == "SYNTHETIC"


def test_counts_agree_with_content(package: PackageResult) -> None:
    manifest = package.manifest
    counts = manifest["counts"]
    assert counts["documents"] == len(manifest["documents"]) == len(EXPECTED_DOCUMENTS)
    assert counts["anchors"] == len(manifest["anchors"])
    assert counts["tables"] == len(manifest["tables"])
    assert counts["defects"] + counts["hard_negatives"] == len(manifest["defects"])
    assert {document["id"] for document in manifest["documents"]} == EXPECTED_DOCUMENTS


def test_document_hashes_match_files(package: PackageResult) -> None:
    for document in package.manifest["documents"]:
        path = package.root / document["path"]
        assert path.is_file(), document["path"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == document["sha256"], document["path"]


def test_every_anchor_has_one_location(package: PackageResult) -> None:
    for anchor in package.manifest["anchors"]:
        location = anchor["location"]
        assert set(location) in ({"page", "bbox"}, {"sheet", "cell"}), anchor["id"]
        if "page" in location:
            assert 1 <= location["page"] <= package.manifest["counts"]["pages"]
            assert len(location["bbox"]) == 4
        else:
            assert isinstance(location["cell"], str) and location["cell"]


def test_anchor_ids_are_stable_hashes(package: PackageResult) -> None:
    import hashlib as _hashlib

    for anchor in package.manifest["anchors"]:
        location = anchor["location"]
        seed = (
            f"{anchor['doc_id']}|{anchor['entity_key']}|{anchor['attribute']}|"
            f"{anchor['literal']}|{location.get('page')}|{location.get('cell')}"
        )
        expected = "anc-" + _hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]
        assert anchor["id"] == expected


def test_readback_pdf_sheets_kmz_slides(package: PackageResult) -> None:
    report = verify_package(package.root)
    assert report.ok, "\n".join(report.problems)


def test_no_unlisted_files(package: PackageResult) -> None:
    listed = {doc["path"] for doc in package.manifest["documents"]} | {"manifest.json"}
    actual = {
        path.relative_to(package.root).as_posix()
        for path in package.root.rglob("*")
        if path.is_file()
    }
    assert actual == listed


@pytest.mark.parametrize(
    ("seed", "expected"),
    [
        (0, "train"),
        (99, "train"),
        (100, "test"),
        (199, "test"),
        (200, "holdout"),
        (-1, "holdout"),
    ],
)
def test_split_boundaries(seed: int, expected: str) -> None:
    assert split_for_seed(seed) == expected


def test_committed_fixture_manifest_is_schema_valid() -> None:
    from roadster import REPO_ROOT

    fixture = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    M.validate(manifest)
    assert manifest["seed"] == 0
    assert manifest["split"] == "train"


def test_seed_changes_bytes(package: PackageResult, tmp_path: Path) -> None:
    other = build_package(8, tmp_path / "seed-8")
    assert other.manifest["seed"] == 8
    canonical = {doc["path"]: doc["sha256"] for doc in package.manifest["documents"]}
    refreshed = {doc["path"]: doc["sha256"] for doc in other.manifest["documents"]}
    assert set(canonical) == set(refreshed)
    # A different seed must change at least one document, so a test cannot pass by accident.
    assert any(canonical[path] != refreshed[path] for path in canonical)
