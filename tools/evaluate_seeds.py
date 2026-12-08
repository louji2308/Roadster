"""Honest held-out evaluation: run the real pipeline and scorer over a seed list.

The generator's seed picks the defect plan (``roadster.synth.plan``), so different seeds move
the defects to different entities and change the injected values. This tool runs the real
``roadster.pipeline.run_pipeline`` and the real ``roadster.assure.run_assurance`` scorer for
every seed, then reports per-seed counts and an aggregate with Wilson 95% intervals.

Nothing is hand-written: every number comes from a recorded run. Outputs go to ``artifacts/``
(git-ignored) or a temporary directory; any other output path is refused.

    uv run python tools/evaluate_seeds.py                      # demo seed + 10 held-out seeds
    uv run python tools/evaluate_seeds.py --seeds 0,2001,2002  # explicit list
    uv run python tools/evaluate_seeds.py --out %TEMP%/roadster-eval
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from statistics import mean
from typing import Any

from roadster import REPO_ROOT
from roadster.assure.runner import run_assurance
from roadster.assure.wilson import wilson_interval
from roadster.pipeline import run_pipeline
from roadster.synth.package import build_package

DEFAULT_SEEDS = (0, *range(2001, 2011))
DEFAULT_OUT = REPO_ROOT / "artifacts" / "validation"
ARTIFACTS_ROOT = (REPO_ROOT / "artifacts").resolve()


def _guarded_out(path: Path) -> Path:
    """Refuse to write outside ``artifacts/`` or the system temporary directory."""
    resolved = path.expanduser().resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    allowed = resolved.is_relative_to(ARTIFACTS_ROOT) or resolved.is_relative_to(temp_root)
    if not allowed:
        raise SystemExit(f"refusing output outside artifacts/ or the temp directory: {resolved}")
    return resolved


def _rate(payload: dict[str, Any] | None) -> dict[str, Any] | None:
    if payload is None:
        return None
    return {key: payload[key] for key in ("value", "numerator", "denominator", "wilson95")}


def _row(seed: int, out: Path) -> dict[str, Any]:
    package = out / "packages" / f"seed-{seed}"
    run_dir = out / "runs" / f"seed-{seed}"
    build_package(seed, package)
    run = run_pipeline(seed=seed, package=package, out=run_dir)
    result = run_assurance(
        findings=run.findings_path,
        manifest=package / "manifest.json",
        extraction=run_dir / "extraction.json",
        out=out / "assurance" / f"seed-{seed}",
    )
    board = result.scoreboard
    if board["status"] != "scored":
        raise RuntimeError(f"seed {seed}: assurance did not score the run: {board['status']}")
    overall = board["overall"]
    accuracy = board["accuracy"]
    hard_negatives = board["hard_negatives"]
    missed_ids = [miss["id"] for miss in board["misses"]]
    missed_families = sorted({miss["family"] for miss in board["misses"]})
    violated = sorted(
        row["family"]
        for row in board["families"]
        if row["kind"] == "hard_negative" and (row["raised"] or 0) > 0
    )
    fp_by_family = {
        row["family"]: row["unanchored"]
        for row in board["families"]
        if row["kind"] == "defect" and (row.get("unanchored") or 0) > 0
    }
    return {
        "seed": seed,
        "findings": run.counts["findings"],
        "raised": overall["raised"],
        "mapped_raised": overall["mapped_raised"],
        "anchored_raised": overall["anchored_raised"],
        "expected": overall["recall"]["denominator"],
        "precision": _rate(overall["precision"]),
        "recall": _rate(overall["recall"]),
        "false_positives": accuracy["false_positives"],
        "false_positives_by_family": fp_by_family,
        "missed_ids": missed_ids,
        "missed_families": missed_families,
        "hard_negatives": {
            "total": hard_negatives["total"],
            "violations": hard_negatives["violations"],
            "silent": hard_negatives["silent"],
            "violated_families": violated,
        },
    }


def _wilson(numerator: int, denominator: int) -> list[float] | None:
    bounds = wilson_interval(numerator, denominator)
    return None if bounds is None else [round(bounds[0], 4), round(bounds[1], 4)]


def _pooled(rows: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    """Pooled rate: sum of numerators over sum of denominators, with a Wilson interval."""
    pairs = [(row[key]["numerator"], row[key]["denominator"]) for row in rows if row[key]]
    if not pairs or sum(denominator for _, denominator in pairs) == 0:
        return None
    numerator = sum(numerator for numerator, _ in pairs)
    denominator = sum(denominator for _, denominator in pairs)
    return {
        "value": round(numerator / denominator, 4),
        "numerator": numerator,
        "denominator": denominator,
        "wilson95": _wilson(numerator, denominator),
    }


def _macro_mean(rows: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    """Unweighted mean of the per-seed rates, with the per-seed range and an approximate CI.

    The Wilson interval is evaluated at the mean rate with the mean denominator. It is
    approximate because the seeds are not independent draws from one population; the per-seed
    range is reported next to it and the pooled interval is the primary estimate.
    """
    pairs = [(row[key]["value"], row[key]["denominator"]) for row in rows if row[key] is not None]
    if not pairs:
        return None
    rates = [rate for rate, _ in pairs]
    denominator = round(mean(denominator for _, denominator in pairs))
    value = round(mean(rates), 4)
    approximate = _wilson(round(value * denominator), denominator) if denominator else None
    return {
        "value": value,
        "min": round(min(rates), 4),
        "max": round(max(rates), 4),
        "seeds": len(rates),
        "wilson95_approximate": approximate,
    }


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    missed_counts: dict[str, int] = {}
    fp_counts: dict[str, int] = {}
    violated: dict[str, int] = {}
    for row in rows:
        for family in row["missed_families"]:
            missed_counts[family] = missed_counts.get(family, 0) + 1
        for family, count in row["false_positives_by_family"].items():
            fp_counts[family] = fp_counts.get(family, 0) + count
        for family in row["hard_negatives"]["violated_families"]:
            violated[family] = violated.get(family, 0) + 1
    hard_negative_total = sum(row["hard_negatives"]["total"] for row in rows)
    hard_negative_violations = sum(row["hard_negatives"]["violations"] for row in rows)
    return {
        "precision": {
            "pooled": _pooled(rows, "precision"),
            "mean": _macro_mean(rows, "precision"),
        },
        "recall": {
            "pooled": _pooled(rows, "recall"),
            "mean": _macro_mean(rows, "recall"),
        },
        "hard_negatives": {
            "total": hard_negative_total,
            "violations": hard_negative_violations,
            "silent": hard_negative_total - hard_negative_violations,
            "silent_rate": round(
                (hard_negative_total - hard_negative_violations) / hard_negative_total, 4
            )
            if hard_negative_total
            else None,
            "wilson95": _wilson(
                hard_negative_total - hard_negative_violations, hard_negative_total
            ),
            "violated_families_across_seeds": dict(sorted(violated.items())),
        },
        "families_missed_across_seeds": dict(sorted(missed_counts.items())),
        "false_positives_across_seeds": dict(sorted(fp_counts.items())),
    }


def _cell(rate: dict[str, Any] | None) -> str:
    if rate is None:
        return "n/a"
    return f"{rate['value']:.4f} ({rate['numerator']}/{rate['denominator']})"


def _markdown(rows: list[dict[str, Any]], aggregate: dict[str, Any]) -> str:
    lines = [
        "MACHINE-GENERATED — FOR OFFICER REVIEW. Synthetic packages only.",
        "",
        "| seed | findings | raised | mapped | anchored | precision | recall | "
        "false positives | families missed | hard negatives violated |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['seed']} | {row['findings']} | {row['raised']} | {row['mapped_raised']} | "
            f"{row['anchored_raised']} | {_cell(row['precision'])} | {_cell(row['recall'])} | "
            f"{row['false_positives']} | {', '.join(row['missed_families']) or '-'} | "
            f"{', '.join(row['hard_negatives']['violated_families']) or '-'} |"
        )
    for key in ("precision", "recall"):
        for kind in ("pooled", "mean"):
            rate = aggregate[key][kind]
            if rate is None:
                continue
            if kind == "pooled":
                bounds = rate["wilson95"]
                text = (
                    f"{rate['value']:.4f} ({rate['numerator']}/{rate['denominator']}), "
                    f"Wilson 95% {bounds[0]:.4f}-{bounds[1]:.4f}"
                )
            else:
                bounds = rate["wilson95_approximate"]
                text = (
                    f"{rate['value']:.4f} (mean of {rate['seeds']} seeds, "
                    f"range {rate['min']:.4f}-{rate['max']:.4f}), "
                    f"approx. Wilson 95% {bounds[0]:.4f}-{bounds[1]:.4f}"
                )
            lines.append(f"- {kind} {key}: {text}")
    held_out = [row for row in rows if row["seed"] != 0]
    demo = [row for row in rows if row["seed"] == 0]
    for label, group in (("held-out seeds", held_out), ("demo seed 0", demo)):
        if not group:
            continue
        for key in ("precision", "recall"):
            rate = _pooled(group, key)
            if rate is None:
                continue
            bounds = rate["wilson95"]
            lines.append(
                f"- {label} pooled {key}: {rate['value']:.4f} "
                f"({rate['numerator']}/{rate['denominator']}), "
                f"Wilson 95% {bounds[0]:.4f}-{bounds[1]:.4f}"
            )
    hard = aggregate["hard_negatives"]
    lines.append(
        f"- hard negatives silent: {hard['silent']}/{hard['total']} ({hard['silent_rate']:.4f})"
    )
    lines.append(
        "- families missed across seeds: "
        + (
            ", ".join(f"{k} x{v}" for k, v in aggregate["families_missed_across_seeds"].items())
            or "-"
        )
    )
    lines.append(
        "- false positives across seeds: "
        + (
            ", ".join(f"{k} x{v}" for k, v in aggregate["false_positives_across_seeds"].items())
            or "none"
        )
    )
    return "\n".join(lines) + "\n"


def _parse_seeds(text: str) -> tuple[int, ...]:
    seeds: list[int] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if ".." in part:
            start, _, end = part.partition("..")
            seeds.extend(range(int(start), int(end) + 1))
        else:
            seeds.append(int(part))
    if not seeds or any(seed < 0 for seed in seeds):
        raise SystemExit("--seeds must be a non-negative list such as 0,2001..2010")
    return tuple(seeds)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seeds",
        default=",".join(str(seed) for seed in DEFAULT_SEEDS),
        help="comma-separated seeds, ranges allowed (default: demo seed 0 plus 2001..2010)",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory")
    args = parser.parse_args()

    seeds = _parse_seeds(args.seeds)
    out = _guarded_out(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [_row(seed, out) for seed in seeds]
    aggregate = _aggregate(rows)
    payload = {"seeds": list(seeds), "rows": rows, "aggregate": aggregate}
    (out / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(_markdown(rows, aggregate), encoding="utf-8")
    print(_markdown(rows, aggregate), end="")
    print(f"raw outputs -> {out}")
    if args.out == DEFAULT_OUT:
        shutil.rmtree(out / "packages", ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
