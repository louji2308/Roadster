"""Check LICENSES.csv against the project licence policy (AGENTS §10, DP-15)."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENCES = ROOT / "LICENSES.csv"

FORBIDDEN = ("AGPL", "SSPL", "BUSL", "COMMONS CLAUSE", "ULTRALYTICS", "PYMUPDF")
REVIEW = ("GPL", "MPL")  # not forbidden outright, but must be consciously recorded


def main() -> int:
    if not LICENCES.is_file():
        print("ERROR: LICENSES.csv missing")
        return 1

    with LICENCES.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    problems = 0
    for row in rows:
        name = (row.get("name") or "").strip()
        licence = (row.get("licence") or "").strip().upper()
        if not name or not licence:
            print(f"FAIL incomplete row: {row}")
            problems += 1
            continue
        if any(token in licence for token in FORBIDDEN):
            print(f"FAIL forbidden licence: {name} = {licence}")
            problems += 1
        elif any(token in licence for token in REVIEW):
            print(f"WARN review licence: {name} = {licence}")

    if problems:
        print(f"\n{problems} licence problem(s)")
        return 1
    print(f"ok   {len(rows)} dependency licence record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
