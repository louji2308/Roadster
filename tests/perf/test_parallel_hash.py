"""Concurrent hashing gives the same digests, in the same order, as hashing one file at a time."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from roadster.ingest.inventory import file_sha256, file_sha256_many


def test_digests_match_hashlib_and_keep_order(tmp_path: Path) -> None:
    sizes = [0, 1, 4 * 1024 * 1024, 4 * 1024 * 1024 + 7, 9 * 1024 * 1024 + 3, 100]
    paths = []
    for index, size in enumerate(sizes):
        path = tmp_path / f"file{index}.bin"
        path.write_bytes(os.urandom(size))
        paths.append(path)
    expected = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
    assert file_sha256_many(paths) == expected
    assert [file_sha256(path) for path in paths] == expected
    assert file_sha256_many([]) == []
    assert file_sha256_many(paths[:1]) == expected[:1]
