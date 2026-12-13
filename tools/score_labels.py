"""Score an independently labelled set of findings: precision with a Wilson 95% interval (P10-09).

The labels file is a CSV kept outside the repository (for example under ~/roadster-private/labels/).
One row per finding. Columns:

    finding_id, family, label, labeller, labelled_on, basis_code

``label`` is TRUE_DEFECT, NOT_DEFECT or UNSURE. UNSURE rows are excluded from the precision
and counted. A row needs a non-empty ``labeller``; the script cannot check that the labeller is
independent of the rule author, so that is recorded in the labels file and in the report.

Recall is not computed. It needs a complete list of the true defects in each document, and no
such list exists yet, so the report says "Recall: not measured" (PLAN D-05).

The script prints counts and ids only; it never reads document content.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from roadster.metrics.wilson import wilson_interval

COLUMNS = ("finding_id", "family", "label", "labeller", "labelled_on", "basis_code")
TRUE_DEFECT = "TRUE_DEFECT"
NOT_DEFECT = "NOT_DEFECT"
UNSURE = "UNSURE"
LABELS = frozenset({TRUE_DEFECT, NOT_DEFECT, UNSURE})


class LabelError(ValueError):
    """A labels file that cannot be scored as written. Nothing is scored from it."""


@dataclass(frozen=True)
class Score:
    labelled: int
    true_defects: int
    not_defects: int
    unsure: int
    unknown_ids: int
    precision: float | None
    interval: tuple[float, float] | None
    families: dict[str, int]


def read_labels(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or tuple(reader.fieldnames) != COLUMNS:
            raise LabelError(f"labels file must have the columns {', '.join(COLUMNS)}")
        rows = [dict(row) for row in reader]
    for number, row in enumerate(rows, start=2):
        if row["label"] not in LABELS:
            raise LabelError(f"line {number}: label must be one of {', '.join(sorted(LABELS))}")
        if not row["labeller"].strip():
            raise LabelError(f"line {number}: labeller is required")
        if not row["finding_id"].strip():
            raise LabelError(f"line {number}: finding_id is required")
    ids = Counter(row["finding_id"] for row in rows)
    duplicates = sorted(fid for fid, count in ids.items() if count > 1)
    if duplicates:
        raise LabelError(f"finding_id appears more than once: {len(duplicates)} id(s)")
    return rows


def score(rows: Iterable[Mapping[str, str]], known_ids: set[str] | None = None) -> Score:
    """Precision over TRUE_DEFECT and NOT_DEFECT; UNSURE is excluded and counted.

    ``known_ids``, when given, are the finding ids of the run. A labelled id that the run does not
    contain is counted as unknown and excluded, so a stale labels file cannot inflate precision.
    """
    labelled = 0
    true_defects = 0
    not_defects = 0
    unsure = 0
    unknown = 0
    families: dict[str, int] = {}
    for row in rows:
        if known_ids is not None and row["finding_id"] not in known_ids:
            unknown += 1
            continue
        labelled += 1
        label = row["label"]
        if label == TRUE_DEFECT:
            true_defects += 1
        elif label == NOT_DEFECT:
            not_defects += 1
        else:
            unsure += 1
        families[row["family"]] = families.get(row["family"], 0) + 1
    decided = true_defects + not_defects
    precision = true_defects / decided if decided else None
    interval = wilson_interval(true_defects, decided)
    return Score(labelled, true_defects, not_defects, unsure, unknown, precision, interval, families)


def report(result: Score) -> str:
    lines = [
        f"labelled findings: {result.labelled}",
        f"  TRUE_DEFECT: {result.true_defects}",
        f"  NOT_DEFECT: {result.not_defects}",
        f"  UNSURE (excluded): {result.unsure}",
        f"  ids not in the run (excluded): {result.unknown_ids}",
    ]
    if result.precision is None or result.interval is None:
        lines.append("Precision: none yet (no decided labels)")
    else:
        low, high = result.interval
        lines.append(
            f"Precision: {result.precision:.3f} (Wilson 95%: {low:.3f} to {high:.3f}, "
            f"n={result.true_defects + result.not_defects})"
        )
    lines.append("Recall: not measured (no complete list of true defects)")
    for family in sorted(result.families):
        lines.append(f"  family {family}: {result.families[family]}")
    return "\n".join(lines)


def _known_ids(findings_path: Path) -> set[str]:
    import json

    data = json.loads(findings_path.read_text(encoding="utf-8"))
    return {item["id"] for item in data["findings"]}


def blank_sheet(findings_path: Path) -> str:
    """A labels CSV with one row per finding and the label columns empty, for a labeller to fill.

    Only the finding id and its rule family are written: no value, quote or document text, so the
    sheet carries nothing from the documents. A row left with an empty label is rejected by `score`.
    """
    import json

    data = json.loads(findings_path.read_text(encoding="utf-8"))
    lines = [",".join(COLUMNS)]
    for item in sorted(data["findings"], key=lambda finding: str(finding["id"])):
        lines.append(f"{item['id']},{item['family']},,,,")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score an independent labels file (P10-09).")
    parser.add_argument("labels", type=Path, help="CSV labels file kept outside the repository")
    parser.add_argument("--findings", type=Path, help="findings.json of the run the labels refer to")
    parser.add_argument(
        "--template",
        action="store_true",
        help="write a blank labels sheet for --findings to LABELS (never overwrites a file) and stop",
    )
    args = parser.parse_args(argv)
    if args.template:
        if args.findings is None:
            print("score_labels: --template needs --findings", file=sys.stderr)
            return 2
        if args.labels.exists():
            print(f"score_labels: {args.labels} exists; not overwritten", file=sys.stderr)
            return 2
        args.labels.write_text(blank_sheet(args.findings), encoding="utf-8")
        print(f"wrote a blank labels sheet for {len(blank_sheet(args.findings).splitlines()) - 1} finding(s)")
        return 0
    try:
        rows = read_labels(args.labels)
    except (LabelError, OSError) as exc:
        print(f"score_labels: {exc}", file=sys.stderr)
        return 2
    known = _known_ids(args.findings) if args.findings else None
    print(report(score(rows, known)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
