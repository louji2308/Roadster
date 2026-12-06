"""Roadster — contract-aware DPR validation (prototype).

Machine output is always labelled for officer review. This package contains only
deterministic, local code: no runtime network calls and no hosted models.
"""

from __future__ import annotations

from pathlib import Path

__version__ = "0.0.1"

REPO_ROOT = Path(__file__).resolve().parent.parent
CONTRACTS_VERSION = (REPO_ROOT / "contracts" / "VERSION").read_text(encoding="utf-8").strip()

REVIEW_NOTICE = "MACHINE-GENERATED — FOR OFFICER REVIEW"
