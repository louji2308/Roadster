"""Explain, per manifest defect, why a finding did or did not match it.

Reads the synthetic seed-0 manifest and a findings file, then writes one line per
expected defect with its reason. Prints family and rule counts only, never cell text.

    uv run python tools/diagnose_defects.py [--findings PATH] [--out PATH]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from roadster import REPO_ROOT
from roadster.assure.mapping import families_of, overlaps
from roadster.assure.scoreboard import RAISED_VERDICTS

MANIFEST = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"
FINDINGS = REPO_ROOT / "artifacts" / "e2e" / "findings.json"
OUT = REPO_ROOT / "artifacts" / "assure" / "diagnose.txt"


def _loc(item: dict[str, Any]) -> str:
    loc = item.get("location") or {}
    if loc.get("sheet") and loc.get("cell"):
        return f"{item.get('doc_id')}/{loc['sheet']}!{loc['cell']}"
    return f"{item.get('doc_id')}/p{loc.get('page')}"


def _finding_anchors(finding: dict[str, Any]) -> str:
    return ", ".join(_loc(e) for e in finding.get("evidence_pair") or [])


def _describe(finding: dict[str, Any]) -> str:
    defect_family, _ = families_of(finding)
    return (
        f"rule={finding.get('rule_id')} family={finding.get('family')} "
        f"mapped={defect_family} verdict={finding.get('verdict')} at [{_finding_anchors(finding)}]"
    )


def _reason(
    defect: dict[str, Any], anchors: list[dict[str, Any]], findings: list[dict[str, Any]]
) -> str:
    family = defect["family"]
    docs = {a["doc_id"] for a in anchors}
    same_doc = [
        f for f in findings if any(e.get("doc_id") in docs for e in f.get("evidence_pair") or [])
    ]
    overlapping = [f for f in same_doc if overlaps(f, anchors)]
    in_family = [f for f in overlapping if families_of(f)[0] == family]
    if any(f.get("verdict") in RAISED_VERDICTS for f in in_family):
        return "MATCHED"
    if in_family:
        verdicts = sorted({str(f.get("verdict")) for f in in_family})
        return f"verdict not raised: {', '.join(verdicts)}"
    if overlapping:
        return "family mismatch: " + _describe(overlapping[0])
    family_on_doc = [f for f in same_doc if families_of(f)[0] == family]
    if family_on_doc:
        return "anchor not overlapping: " + _describe(family_on_doc[0])
    if same_doc:
        return f"no finding with family {family} on anchor document ({len(same_doc)} other findings there)"
    return "no finding at all on anchor document"


def diagnose(manifest: dict[str, Any], findings: list[dict[str, Any]]) -> list[str]:
    index = {a["id"]: a for a in manifest.get("anchors", [])}
    lines: list[str] = []
    reasons: Counter[str] = Counter()
    matched_any: set[int] = set()
    for defect in manifest["defects"]:
        if defect["must_stay_silent"]:
            continue
        anchors = [index[a] for a in defect["anchor_ids"] if a in index]
        reason = _reason(defect, anchors, findings)
        reasons[reason.split(":")[0]] += 1
        lines.append(
            f"{defect['id']} {defect['family']} expected={defect['expected_verdict']} -> {reason}"
        )
        for i, f in enumerate(findings):
            if overlaps(f, anchors) and families_of(f)[0] == defect["family"]:
                matched_any.add(i)
    lines.append("")
    lines.append("== reason counts ==")
    lines.extend(f"{k}: {v}" for k, v in sorted(reasons.items()))
    lines.append("")
    lines.append("== raised findings with no defect anchor (unmatched) ==")
    unmatched: Counter[tuple[str, str]] = Counter()
    for i, f in enumerate(findings):
        if f.get("verdict") in RAISED_VERDICTS and i not in matched_any:
            unmatched[(str(f.get("rule_id")), str(families_of(f)[0]))] += 1
    lines.extend(f"rule={r} mapped={m}: {n}" for (r, m), n in sorted(unmatched.items()))
    lines.append("")
    lines.append("== findings by rule / family / verdict ==")
    counts = Counter(
        (str(f.get("rule_id")), str(f.get("family")), str(f.get("verdict"))) for f in findings
    )
    lines.extend(f"{r} | {fam} | {v}: {n}" for (r, fam, v), n in sorted(counts.items()))
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--findings", type=Path, default=FINDINGS)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    payload = json.loads(args.findings.read_text(encoding="utf-8"))
    findings = payload["findings"] if isinstance(payload, dict) else payload
    text = "\n".join(diagnose(manifest, findings)) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"diagnostics -> {args.out}")


if __name__ == "__main__":
    main()
