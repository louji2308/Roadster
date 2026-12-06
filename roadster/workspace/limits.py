"""Limits for workspace packages, read from the environment unless a caller passes its own.

Defaults suit a local machine: 500 MB upload, 2000 entries, 2 GB unpacked, compression ratio 200.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

MB = 1024 * 1024
DEFAULT_MAX_UPLOAD_MB = 500
DEFAULT_MAX_ENTRIES = 2000
DEFAULT_MAX_UNPACKED_MB = 2048
DEFAULT_MAX_RATIO = 200
RATIO_JUDGED_FROM_BYTES = MB


@dataclass(frozen=True)
class PackageLimits:
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_MB * MB
    max_entries: int = DEFAULT_MAX_ENTRIES
    max_unpacked_bytes: int = DEFAULT_MAX_UNPACKED_MB * MB
    max_ratio: int = DEFAULT_MAX_RATIO


def _positive_int(source: Mapping[str, str], name: str, default: int) -> int:
    raw = source.get(name, "").strip()
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value > 0 else default


def limits_from_env(env: Mapping[str, str] | None = None) -> PackageLimits:
    source = os.environ if env is None else env
    return PackageLimits(
        max_upload_bytes=_positive_int(source, "ROADSTER_MAX_UPLOAD_MB", DEFAULT_MAX_UPLOAD_MB)
        * MB,
        max_entries=_positive_int(source, "ROADSTER_MAX_PACKAGE_ENTRIES", DEFAULT_MAX_ENTRIES),
        max_unpacked_bytes=_positive_int(source, "ROADSTER_MAX_UNPACKED_MB", DEFAULT_MAX_UNPACKED_MB)
        * MB,
        max_ratio=_positive_int(source, "ROADSTER_MAX_COMPRESSION_RATIO", DEFAULT_MAX_RATIO),
    )
