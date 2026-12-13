"""Ablation by rule family (P10-10): run the package once in full, then once per family with that
family switched off, and report how many candidates and findings each family accounts for.

Counts only. The report never prints document text, values or finding content. Each run writes its
own output folder under the given output directory; put that folder outside the repository.

Usage: uv run python tools/ablate.py <package folder> <output folder>
"""

from __future__ import annotations

import sys
from pathlib import Path

from roadster.pipeline.cache import read_json
from roadster.pipeline.run import run_pipeline


def family_names(candidates_path: Path) -> list[str]:
    return sorted({str(item["family"]) for item in read_json(candidates_path)})


def table(full: dict[str, int], rows: list[tuple[str, dict[str, int]]]) -> str:
    lines = [
        f"full run: candidates {full['candidates']}, findings {full['findings']}",
        "family                 candidates removed   findings removed",
    ]
    for family, counts in rows:
        lines.append(
            f"{family:<22} {full['candidates'] - counts['candidates']:>18} "
            f"{full['findings'] - counts['findings']:>18}"
        )
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    package, out = Path(argv[0]), Path(argv[1])
    full_result = run_pipeline(package=package, out=out / "full")
    full = {"candidates": full_result.counts["candidates"], "findings": full_result.counts["findings"]}
    rows: list[tuple[str, dict[str, int]]] = []
    for family in family_names(out / "full" / "candidates.json"):
        result = run_pipeline(
            package=package, out=out / f"without-{family}", disabled_families=frozenset({family})
        )
        rows.append(
            (family, {"candidates": result.counts["candidates"], "findings": result.counts["findings"]})
        )
    print(table(full, rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
