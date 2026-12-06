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


def test_seed_zero_is_byte_identical_in_two_directories(tmp_path: Path) -> None:
    """The committed fixture's seed must reproduce files, not just values.

    Two builds land in differently named directories: any absolute path, wall-clock
    timestamp or interpreter-dependent compression in a renderer shows up as a byte
    difference here (and as ``synth --check`` drift against the committed fixture).
    """
    first = build_package(0, tmp_path / "seed-0-copy-a").root
    time.sleep(1.1)
    second = build_package(0, tmp_path / "seed-0-copy-b").root

    left = _digests(first)
    right = _digests(second)
    assert set(left) == set(right)
    differing = sorted(name for name in left if left[name] != right[name])
    assert not differing, f"non-reproducible artefacts: {differing}"
    # Text is written with "\n" on every platform: text mode would insert os.linesep.
    assert b"\r\n" not in (first / "manifest.json").read_bytes()
