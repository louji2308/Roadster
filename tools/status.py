"""Write docs/STATUS.md from the latest run record and the public manifest (P3-09).

The file holds only counts, fixed enumeration values, public file names, SHA-256 values and the run
id. Each value is checked against its allowed form before it is written. Anything else is refused
and nothing is written, so document text cannot reach the status file.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from contracts.models import DocType, EmptyState, Mode, Severity, Verdict
from roadster.pipeline.cache import read_json
from roadster.pipeline.run import STEPS
from roadster.workspace.classify import (
    NOT_A_DOCUMENT,
    PACKAGE_MANIFEST,
    READABLE,
    UNSUPPORTED_FORMAT,
)
from roadster.workspace.packages import PACKAGE_MANIFEST_FILE, RUN_DIR
from roadster.workspace.view import VIEW_FILE, VIEW_SCHEMA

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT / "data" / "public"
MANIFEST = PUBLIC_DIR / "MANIFEST.csv"
OUTPUT = ROOT / "docs" / "STATUS.md"
DEFAULT_WORKSPACE = ROOT / ".private" / "public-api" / "workspaces" / "PUBLIC-01"
NOTICE = "MACHINE-GENERATED — FOR OFFICER REVIEW"
NOT_TYPED = "NOT_TYPED"
NOT_STORED = "NOT_STORED"
STEP_STATES = frozenset({"ran", "cached", "absent"})
STATUSES = frozenset({READABLE, UNSUPPORTED_FORMAT, NOT_A_DOCUMENT, PACKAGE_MANIFEST, NOT_STORED})
TYPES = frozenset({member.value for member in DocType} | {NOT_TYPED})
MODES = frozenset(member.value for member in Mode)
CLAIM_STATES = ("VALUE", *(member.value for member in EmptyState))
VERDICTS = tuple(member.value for member in Verdict)
SEVERITIES = tuple(member.value for member in Severity)
RUN_ID = re.compile(r"run-[0-9a-f]{12}")
SHA256 = re.compile(r"[0-9a-f]{64}")
PUBLIC_NAME = re.compile(r"[a-z0-9_]+")
PROJECT_ID = re.compile(r"[A-Za-z0-9-]+")


class StatusError(RuntimeError):
    """Nothing is written. The message names the field only, never the value."""


@dataclass(frozen=True)
class PublicFile:
    name: str
    sha256: str
    verified: bool


def _count(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise StatusError("a count is not a non-negative integer")
    return value


def _token(value: object, allowed: Collection[str]) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise StatusError("a field holds a value outside its allowed set")
    return value


def _pattern(value: object, pattern: re.Pattern[str], label: str) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise StatusError(f"{label} is not in its allowed form")
    return value


def _doc_type(value: object) -> str:
    return NOT_TYPED if value is None else _token(value, TYPES)


def _seconds(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise StatusError("the runtime is not a non-negative number")
    return f"{value:.1f} s"


def _records(value: object, label: str) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise StatusError(f"the run record has no {label} list")
    records = [item for item in value if isinstance(item, dict)]
    if len(records) != len(value):
        raise StatusError(f"the run record has a malformed {label} entry")
    return records


def _load_view(workspace: Path) -> dict[str, Any]:
    path = workspace / RUN_DIR / VIEW_FILE
    if not path.is_file():
        raise StatusError("no run record in the workspace; run the pipeline first")
    payload = read_json(path)
    if not isinstance(payload, dict) or payload.get("schema") != VIEW_SCHEMA:
        raise StatusError("the run record has an unknown schema")
    return payload


def _package_files(workspace: Path) -> list[dict[str, Any]]:
    path = workspace / PACKAGE_MANIFEST_FILE
    if not path.is_file():
        raise StatusError("no package manifest in the workspace")
    payload = read_json(path)
    if not isinstance(payload, dict):
        raise StatusError("the package manifest is malformed")
    return _records(payload.get("files"), "package file")


def _public_files() -> tuple[list[PublicFile], int]:
    with MANIFEST.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    files: list[PublicFile] = []
    not_fetched = 0
    for row in rows:
        if not (row.get("sha256") or "").strip():
            not_fetched += 1
            continue
        name = _pattern(row.get("name"), PUBLIC_NAME, "public file name")
        digest = _pattern(row.get("sha256"), SHA256, "SHA-256")
        path = PUBLIC_DIR / f"{name}.pdf"
        if not path.is_file():
            raise StatusError("a fetched public file is missing from data/public")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        files.append(PublicFile(name=f"{name}.pdf", sha256=digest, verified=actual == digest))
    return files, not_fetched


def _documents(
    workspace: Path, public: list[PublicFile]
) -> tuple[list[list[str]], Counter[tuple[str, str]]]:
    files = _package_files(workspace)
    by_sha = {str(item.get("sha256")): item for item in files}
    rows: list[list[str]] = []
    for public_file in public:
        entry = by_sha.get(public_file.sha256)
        if entry is None:
            status, doc_type = NOT_STORED, NOT_TYPED
        else:
            status = _token(entry.get("status"), STATUSES)
            doc_type = _doc_type(entry.get("document_type"))
        verified = "YES" if public_file.verified else "NO"
        rows.append([public_file.name, public_file.sha256, verified, doc_type, status])
    tally: Counter[tuple[str, str]] = Counter()
    for item in files:
        if item.get("status") != PACKAGE_MANIFEST:
            tally[(_token(item.get("status"), STATUSES), _doc_type(item.get("document_type")))] += 1
    return rows, tally


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return [*lines, ""]


def render(workspace: Path) -> str:
    view = _load_view(workspace)
    raw_counts = view.get("counts")
    if not isinstance(raw_counts, dict) or not raw_counts:
        raise StatusError("the run record has no counts")
    counts: dict[str, Any] = raw_counts
    run_id = _pattern(view.get("run_id"), RUN_ID, "run id")
    project_id = _pattern(view.get("project_id"), PROJECT_ID, "project id")
    mode = _token(view.get("mode"), MODES)
    steps = view.get("steps")
    if not isinstance(steps, dict):
        raise StatusError("the run record has no step states")
    step_text = " ".join(f"{name}={_token(steps.get(name), STEP_STATES)}" for name in STEPS)
    runtime = "not recorded" if view.get("runtime_seconds") is None else _seconds(view["runtime_seconds"])
    notes = view.get("notes")
    if not isinstance(notes, list):
        raise StatusError("the run record has no notes list")

    public, not_fetched = _public_files()
    document_rows, type_status = _documents(workspace, public)
    attempted = _count(counts.get("documents_attempted"))
    read = _count(counts.get("documents_read"))
    if read > attempted:
        raise StatusError("documents read exceed documents attempted")

    claims = _records(view.get("claims"), "claim")
    claim_tally = Counter(_token(item.get("empty_state") or "VALUE", CLAIM_STATES) for item in claims)

    coverage_view = view.get("coverage")
    coverage = _records(
        coverage_view.get("documents") if isinstance(coverage_view, dict) else None,
        "document coverage",
    )
    eligible = sum(_count(item.get("eligible")) for item in coverage)
    checked = sum(_count(item.get("checked")) for item in coverage)
    unassessed = sum(_count(item.get("unassessed")) for item in coverage)
    reviewed = sum(_count(item.get("reviewed", 0)) for item in coverage)
    unreadable = sum(len(item.get("unreadable_pages") or []) for item in coverage)
    blocked = sum(_count(item.get("blocked_findings")) for item in coverage)
    unconfirmed = sum(1 for item in coverage if item.get("type_unconfirmed") is True)

    findings = _records(view.get("findings"), "finding")
    if len(findings) != _count(counts.get("findings")):
        raise StatusError("the findings list and the findings count disagree")
    verdict_tally = Counter(_token(item.get("verdict"), VERDICTS) for item in findings)
    severity_tally = Counter(_token(item.get("severity"), SEVERITIES) for item in findings)

    lines = [
        "# Public-set pipeline status",
        "",
        f"{NOTICE}.",
        "",
        "Machine-generated run summary written by `tools/status.py` from the latest run record and "
        "`data/public/MANIFEST.csv`. It holds counts, fixed enumeration values, public file names and "
        "SHA-256 values only. Regenerate it after each run; do not edit it by hand.",
        "",
        "## Run",
        "",
        *_table(
            ["Item", "Value"],
            [
                ["Run id", run_id],
                ["Project", project_id],
                ["Mode", mode],
                ["Runtime", runtime],
                ["Steps", step_text],
                ["Notes", str(len(notes))],
            ],
        ),
        "## Public documents",
        "",
        *_table(
            ["File", "SHA-256", "Verified", "Type", "Status"],
            document_rows,
        ),
        f"Manifest rows without a fetched file: {not_fetched} (not listed).",
        "",
        "## Documents by type and status",
        "",
        *_table(
            ["Status", "Type", "Files"],
            [[status, doc_type, str(total)] for (status, doc_type), total in sorted(type_status.items())],
        ),
        "## Pages and documents",
        "",
        *_table(
            ["Measure", "Count"],
            [
                ["Documents attempted", str(attempted)],
                ["Documents read", str(read)],
                ["Documents abstained", str(attempted - read)],
                ["Pages read", str(_count(counts.get("pages_read")))],
                ["Pages abstained", str(_count(counts.get("pages_unread")))],
            ],
        ),
        "## Claims by state",
        "",
        *_table(
            ["State", "Claims"],
            [[state, str(claim_tally.get(state, 0))] for state in CLAIM_STATES],
        ),
        "## Coverage",
        "",
        *_table(
            ["Measure", "Count"],
            [
                ["Eligible", str(eligible)],
                ["Checked", str(checked)],
                ["Unassessed", str(unassessed)],
                ["Reviewed", str(reviewed)],
                ["Unreadable pages", str(unreadable)],
                ["Blocked findings", str(blocked)],
                ["Documents with unconfirmed type", str(unconfirmed)],
            ],
        ),
        "## Candidates and findings",
        "",
        *_table(
            ["Measure", "Count"],
            [
                ["Candidates", str(_count(counts.get("candidates")))],
                ["Findings", str(len(findings))],
            ],
        ),
        "Candidates carry no verdict or severity; those are set on the findings.",
        "",
        "### Findings by verdict",
        "",
        *_table(["Verdict", "Findings"], [[verdict, str(verdict_tally.get(verdict, 0))] for verdict in VERDICTS]),
        "### Findings by severity",
        "",
        *_table(
            ["Severity", "Findings"],
            [[severity, str(severity_tally.get(severity, 0))] for severity in SEVERITIES],
        ),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write docs/STATUS.md from the latest run record (P3-09)")
    parser.add_argument(
        "--workspace",
        type=Path,
        default=DEFAULT_WORKSPACE,
        help="workspace folder whose run record is reported",
    )
    args = parser.parse_args(argv)
    try:
        text = render(args.workspace)
    except StatusError as exc:
        print(f"status: refused, nothing written: {exc}", file=sys.stderr)
        return 2
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
