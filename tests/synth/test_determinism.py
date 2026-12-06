"""Determinism: the same seed must reproduce the same manifest and the same bytes."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

from roadster.synth.package import build_package


def _digests(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def test_same_seed_reproduces_manifest_and_bytes(tmp_path: Path) -> None:
    first = build_package(101, tmp_path / "first")
    # Cross a wall-clock second so any leaked ``datetime.now()`` in a workbook or PDF
    # metadata changes the bytes; a deterministic renderer is unaffected.
    time.sleep(1.1)
    second = build_package(101, tmp_path / "second")

    assert first.manifest == second.manifest
    assert _digests(first.root) == _digests(second.root)


def test_manifest_bytes_are_stable(tmp_path: Path) -> None:
    first = build_package(102, tmp_path / "a").root / "manifest.json"
    time.sleep(1.1)
    second = build_package(102, tmp_path / "b").root / "manifest.json"
    assert first.read_bytes() == second.read_bytes()
    assert first.read_text(encoding="utf-8").endswith("\n")
