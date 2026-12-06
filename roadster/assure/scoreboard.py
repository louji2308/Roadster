"""Scoreboard: findings compared with the synthetic manifest's defect list.

Numbers exist only when a findings file was supplied (a recorded run). Without one
the scoreboard reports `not run` and carries the expected defects with no metrics.
"""

from __future__ import annotations

from typing import Any

from roadster.assure.mapping import families_of, overlaps
from roadster.assure.wilson import wilson_interval

RAISED_VERDICTS = frozenset({"CONFLICT", "NON_COMPLIANT"})
NOT_RUN = "not run"
SCORED = "scored"
ADVISORY = "ADVISORY"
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


def _defects_by_family(manifest: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    index = {anchor["id"]: anchor for anchor in manifest.get("anchors", [])}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for defect in manifest["defects"]:
        anchors = [index[a] for a in defect["anchor_ids"] if a in index]
        grouped.setdefault(defect["family"], []).append(
            {"id": defect["id"], "title": defect["title"], "anchors": anchors}
        )
    return grouped


def _match(defects: list[dict[str, Any]], findings: list[dict[str, Any]]) -> tuple[set[str], int]:
    """Return (defect ids detected, raised findings anchored to a defect of the family)."""
    detected: set[str] = set()
    anchored = 0
    for finding in findings:
        hits = [d for d in defects if overlaps(finding, d["anchors"])]
        if not hits:
            continue
        anchored += 1
        open_hits = [d["id"] for d in hits if d["id"] not in detected]
        if open_hits:
            detected.add(open_hits[0])
    return detected, anchored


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
        "overall": None,
        "advisory": None,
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

    raised_all = [f for f in findings if f.get("verdict") in RAISED_VERDICTS]
    total_raised = len(raised_all)
    by_defect: dict[str, list[dict[str, Any]]] = {}
    by_hard_negative: dict[str, list[dict[str, Any]]] = {}
    advisory: dict[str, int] = {}
    mapped_raised = 0
    for finding in raised_all:
        defect_family, hn_family = families_of(finding)
        if defect_family is None:
            key = str(finding.get("rule_id") or finding.get("family"))
            advisory[key] = advisory.get(key, 0) + 1
        else:
            mapped_raised += 1
            by_defect.setdefault(defect_family, []).append(finding)
        if hn_family is not None:
            by_hard_negative.setdefault(hn_family, []).append(finding)

    defects_index = _defects_by_family(manifest)
    detected_total = 0
    expected_total = 0
    hn_total = 0
    hn_violations = 0
    anchored_total = 0
    out_rows: list[dict[str, Any]] = []

    for family, row in rows.items():
        n = row["expected"]
        if row["kind"] == "hard_negative":
            _, k = _match(defects_index.get(family, []), by_hard_negative.get(family, []))
            hn_total += n
            hn_violations += k
            out_rows.append(
                {
                    **row,
                    "raised": k,
                    "unanchored": len(by_hard_negative.get(family, [])) - k,
                    "silent": k == 0,
                    "detected": None,
                    "recall": None,
                    "precision": None,
                }
            )
            continue
        raw = by_defect.get(family, [])
        detected_ids, k = _match(defects_index.get(family, []), raw)
        detected = len(detected_ids)
        expected_total += n
        detected_total += detected
        anchored_total += k
        out_rows.append(
            {
                **row,
                "mapped": len(raw),
                "raised": k,
                "unanchored": len(raw) - k,
                "detected": detected,
                "recall": _rate(detected, n),
                "precision": _rate(detected, k),
            }
        )
        for defect in defects_index.get(family, []):
            if defect["id"] in detected_ids:
                continue
            if not raw:
                reason = "no raised finding in family"
            elif k == 0:
                reason = "raised finding not anchored to a defect of this family"
            else:
                reason = "no anchored finding for this defect"
            base["misses"].append(
                {"id": defect["id"], "family": family, "title": defect["title"], "reason": reason}
            )

    advisory_count = sum(advisory.values())
    false_positives = mapped_raised - anchored_total
    false_negatives = expected_total - detected_total
    base["families"] = out_rows
    base["accuracy"] = {
        "sample_size": expected_total + hn_total,
        "precision": _ratio(anchored_total, mapped_raised),
        "recall": _ratio(detected_total, expected_total),
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }
    base["overall"] = {
        "raised": total_raised,
        "mapped_raised": mapped_raised,
        "anchored_raised": anchored_total,
        "duplicate_anchored": anchored_total - detected_total,
        "precision": _rate(anchored_total, mapped_raised),
        "recall": _rate(detected_total, expected_total),
        "unmatched_raised": false_positives,
    }
    base["advisory"] = {
        "label": ADVISORY,
        "count": advisory_count,
        "by_rule": dict(sorted(advisory.items())),
    }
    base["unmapped_rules"] = base["advisory"]["by_rule"]
    base["hard_negatives"] = {
        "total": hn_total,
        "violations": hn_violations,
        "silent": hn_total - hn_violations,
        "silent_rate": _rate(hn_total - hn_violations, hn_total),
    }
    return base
