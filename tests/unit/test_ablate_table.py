"""P10-10: the ablation report arithmetic. Counts are built in code."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location("ablate", ROOT / "tools" / "ablate.py")
assert _SPEC and _SPEC.loader
ablate = importlib.util.module_from_spec(_SPEC)
sys.modules["ablate"] = ablate
_SPEC.loader.exec_module(ablate)


def test_removed_counts_are_full_minus_without() -> None:
    full = {"candidates": 5, "findings": 3}
    text = ablate.table(full, [("ARITH", {"candidates": 2, "findings": 1})])
    assert "ARITH" in text
    line = next(line for line in text.splitlines() if line.startswith("ARITH"))
    assert line.split()[-2:] == ["3", "2"]
