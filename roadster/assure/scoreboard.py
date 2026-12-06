"""Scoreboard: findings compared with the synthetic manifest's defect list.

Numbers exist only when a findings file was supplied (a recorded run). Without one
the scoreboard reports `not run` and carries the expected defects with no metrics.
"""

from __future__ import annotations

from typing import Any

from roadster.assure.wilson import wilson_interval

RAISED_VERDICTS = frozenset({"CONFLICT", "NON_COMPLIANT"})
NOT_RUN = "not run"
SCORED = "scored"
ACCURACY_KEYS = ("sample_size", "precision", "recall", "false_positives", "false_negatives")
COVERAGE_KEYS = ("rule_id", "eligible", "checked", "unassessed", "reviewed", "unreadable_pages")


def contract_view(detail: dict[str, Any]) -> dict[str, Any]:
    """Project the detail scoreboard onto the API contract's ScoreboardResponse keys."""
    accuracy = detail.get("accuracy")
    return {
        "mode": detail["mode"],
        "run_id": detail.get("run_id"),
        "accuracy": None if accuracy is None else {k: accuracy[k] for k in ACCURACY_KEYS},
        "coverage": [{k: row[k] for k in COVERAGE_KEYS} for row in detail.get("coverage", [])],
    }


def _ratio(numerator: int, denominator: int) -> float | None:
    return None if denominator == 0 else numerator / denominator


def _interval(numerator: int, denominator: int) -> list[float] | None:
    bounds = wilson_interval(numerator, denominator)
    return None if bounds is None else [round(bounds[0], 4), round(bounds[1], 4)]


def _rate(numerator: int, denominator: int) -> dict[str, Any] | None:
    value = _ratio(numerator, denominator)
    if value is None:
        return None
    return {
        "value": round(value, 4),
        "numerator": numerator,
        "denominator": denominator,
        "wilson95": _interval(numerator, denominator),
    }


def _family_rows(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for defect in manifest["defects"]:
        family = defect["family"]
        row = rows.setdefault(
            family,
            {
                "family": family,
                "title": defect["title"],
                "kind": "hard_negative" if defect["must_stay_silent"] else "defect",
                "expected": 0,
                "expected_ids": [],
            },
        )
        row["expected"] += 1
        row["expected_ids"].append(defect["id"])
    return rows


def _raised_by_family(findings: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for finding in findings:
        if finding.get("verdict") in RAISED_VERDICTS:
            family = str(finding.get("family"))
            counts[family] = counts.get(family, 0) + 1
    return counts


def build_scoreboard(
    manifest: dict[str, Any],
    findings: list[dict[str, Any]] | None,
    *,
    run_id: str | None,
    mode: str = "SYNTHETIC",
    coverage: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build the scoreboard payload. `findings=None` means no recorded run."""
    rows = _family_rows(manifest)
    coverage_rows = coverage or []
    base: dict[str, Any] = {
        "mode": mode,
        "watermark": "SYNTHETIC" if mode == "SYNTHETIC" else None,
        "status": NOT_RUN if findings is None else SCORED,
        "run_id": run_id,
        "manifest_seed": manifest["generator"]["seed"],
        "accuracy": None,
        "coverage": coverage_rows,
        "families": [],
        "misses": [],
        "hard_negatives": None,
    }
    if findings is None:
        base["families"] = [
            {**row, "detected": None, "recall": None, "raised": None, "precision": None}
            for row in rows.values()
        ]
        base["misses"] = [
            {"id": d["id"], "family": d["family"], "title": d["title"], "reason": NOT_RUN}
            for d in manifest["defects"]
            if not d["must_stay_silent"]
        ]
        return base

    raised = _raised_by_family(findings)
    total_raised = sum(raised.values())
    detected_total = 0
    tp_total = 0
    expected_total = 0
    hn_total = 0
    hn_violations = 0
    out_rows: list[dict[str, Any]] = []

    for family, row in rows.items():
        k = raised.get(family, 0)
        n = row["expected"]
        if row["kind"] == "hard_negative":
            hn_total += n
            hn_violations += k
            out_rows.append(
                {
                    **row,
                    "raised": k,
                    "silent": k == 0,
                    "detected": None,
                    "recall": None,
                    "precision": None,
                }
            )
            continue
        detected = min(n, k)
        expected_total += n
        detected_total += detected
        tp_total += detected
        out_rows.append(
            {
                **row,
                "raised": k,
                "detected": detected,
                "recall": _rate(detected, n),
                "precision": _rate(detected, k),
            }
        )
        if detected < n:
            for defect_id in row["expected_ids"][detected:]:
                title = next(d["title"] for d in manifest["defects"] if d["id"] == defect_id)
                reason = "no raised finding in family" if k == 0 else "fewer findings than defects"
                base["misses"].append(
                    {"id": defect_id, "family": family, "title": title, "reason": reason}
                )

    unmatched = total_raised - sum(raised.get(f, 0) for f in rows)
    false_positives = total_raised - tp_total
    false_negatives = expected_total - detected_total
    base["families"] = out_rows
    base["accuracy"] = {
        "sample_size": expected_total + hn_total,
        "precision": _ratio(tp_total, total_raised),
        "recall": _ratio(detected_total, expected_total),
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }
    base["overall"] = {
        "raised": total_raised,
        "precision": _rate(tp_total, total_raised),
        "recall": _rate(detected_total, expected_total),
        "unmatched_raised": unmatched,
    }
    base["hard_negatives"] = {
        "total": hn_total,
        "violations": hn_violations,
        "silent": hn_total - hn_violations,
        "silent_rate": _rate(hn_total - hn_violations, hn_total),
    }
    return base
