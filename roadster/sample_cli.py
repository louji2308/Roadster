"""Structure-only sample commands: `sample-recon`, `sample-run` and `sample-summary`.

The sample lives in ``$ROADSTER_PRIVATE/sample``. These commands print numbers, fixed labels and
hashes only: never a document name, text, cell, value or finding field taken from a document.
Outputs go to ROADSTER_PRIVATE/sample-run, outside the repository (PLAN D-17).
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import subprocess
import sys
import time
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

from contracts.models import ReviewStatus, Severity, Verdict

from roadster import REPO_ROOT
from roadster.extract.isolation import recon_document_isolated
from roadster.privacy import private_root

SAMPLE_FOLDER = "sample"
RUN_DIR = private_root() / "sample-run"
RUN_RECORD = "run.json"
FINDINGS_FILE = "findings.json"
LEDGER_FILE = "ledger.sqlite"
SUMMARY_FILE = "summary.txt"
EXPORT_DIR = private_root() / "submission" / "private-outputs"
DOCUMENT_SUFFIXES = (".pdf", ".xlsx", ".kmz", ".pptx")
RECON_SUFFIXES = frozenset({".pdf", ".xlsx"})
SAMPLE_COMMANDS = ("sample-recon", "sample-run", "sample-summary", "sample-export")


class Refused(Exception):
    """Raised before any document is read; the message is a fixed label."""


def add_sample_commands(sub: Any) -> None:
    sub.add_parser("sample-recon", help="structure-only inventory of the private sample")
    sub.add_parser("sample-run", help="run the pipeline on the private sample; outputs go to ROADSTER_PRIVATE")
    sub.add_parser("sample-summary", help="numbers-only summary of the last sample run")
    sub.add_parser(
        "sample-export", help="copy the last run's structure-only outputs to submission/"
    )


def run_sample_command(command: str) -> int:
    handlers = {
        "sample-recon": _recon,
        "sample-run": _run,
        "sample-summary": _summary,
        "sample-export": _export,
    }
    try:
        return handlers[command]()
    except Refused as error:
        print(f"{command}: refused · {error}", file=sys.stderr)
        return 2


def _sample_folder() -> Path:
    folder = (private_root() / SAMPLE_FOLDER).resolve()
    if folder == REPO_ROOT or REPO_ROOT in folder.parents:
        raise Refused("sample folder is inside the repository")
    if not folder.is_dir():
        raise Refused("no sample folder under ROADSTER_PRIVATE")
    return folder


def _documents(folder: Path) -> list[Path]:
    return sorted(
        path
        for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() in DOCUMENT_SUFFIXES
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _recon() -> int:
    documents = _documents(_sample_folder())
    kinds = Counter(path.suffix.lower().removeprefix(".") for path in documents)
    totals: Counter[str] = Counter()
    text_layer = {"yes": 0, "no": 0}
    unreadable = 0
    for path in documents:
        if path.suffix.lower() not in RECON_SUFFIXES:
            continue
        counts = recon_document_isolated(path)
        if counts is None:
            unreadable += 1
            continue
        totals.update(counts)
        if path.suffix.lower() == ".pdf":
            text_layer["yes" if counts["text_pages"] > 0 else "no"] += 1
    digest = hashlib.sha256("".join(sorted(_sha256(path) for path in documents)).encode())

    print(
        f"sample-recon · files {len(documents)} · pdf {kinds['pdf']} · xlsx {kinds['xlsx']}"
        f" · kmz {kinds['kmz']} · pptx {kinds['pptx']}"
    )
    print(
        f"  pdf pages {totals['pdf_pages']} · text layer yes {text_layer['yes']}"
        f" no {text_layer['no']} · ruled tables {totals['ruled_tables']}"
    )
    print(
        f"  workbook sheets {totals['sheets']} · formulas {totals['formulas']}"
        f" · error cells {totals['errors']}"
    )
    print(f"  unreadable {unreadable} · kmz and pptx not inspected by recon")
    print(f"  inventory digest {digest.hexdigest()[:16]}")
    return 0


def _run() -> int:
    from roadster.pipeline import run_pipeline
    from roadster.pipeline.folder_ingest import stage_folder

    folder = _sample_folder()
    started = time.perf_counter()
    try:
        if (folder / "manifest.json").is_file():
            result = run_pipeline(package=folder, out=RUN_DIR)
        else:
            with stage_folder(folder, RUN_DIR) as staged:
                result = run_pipeline(package=staged, out=RUN_DIR)
    except Exception as error:
        print(f"sample-run: failed · {type(error).__name__}", file=sys.stderr)
        return 1
    seconds = round(time.perf_counter() - started, 1)
    counts = result.counts
    record = {
        "seconds": seconds,
        "counts": counts,
        "steps": result.steps,
        "notes": len(result.notes),
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / RUN_RECORD).write_text(json.dumps(record, sort_keys=True), encoding="utf-8")

    print(f"sample-run · seconds {seconds} · notes {len(result.notes)} · outputs in ROADSTER_PRIVATE/sample-run")
    print(
        f"  documents {counts['documents']} · read {counts['documents_read']}"
        f" · abstained {counts['documents_abstained']}"
    )
    print(
        f"  claims {counts['claims']} · empty {counts['claims_empty']}"
        f" · candidates {counts['candidates']} · findings {counts['findings']}"
    )
    print("  steps " + " ".join(f"{name}={state}" for name, state in result.steps.items()))
    return 0


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True, check=False
    )


def _export_folder() -> Path:
    folder = EXPORT_DIR.resolve()
    if folder == REPO_ROOT:
        raise Refused("export folder is the repository root")
    if REPO_ROOT not in folder.parents:
        return folder
    relative = folder.relative_to(REPO_ROOT).as_posix()
    if _git("check-ignore", "-q", "--", f"{relative}/{SUMMARY_FILE}").returncode != 0:
        raise Refused("export folder is inside the repository and not git-ignored")
    if _git("ls-files", "--", relative).stdout.strip():
        raise Refused("export folder contains git-tracked files")
    return folder


def _export() -> int:
    folder = _export_folder()
    inputs = {_sha256(path) for path in _sample_folder().rglob("*") if path.is_file()}
    summary = io.StringIO()
    with redirect_stdout(summary):
        status = _summary()
    if status != 0:
        return status
    folder.mkdir(parents=True, exist_ok=True)
    (folder / SUMMARY_FILE).write_text(summary.getvalue(), encoding="utf-8")
    for name in (RUN_RECORD, FINDINGS_FILE):
        shutil.copyfile(RUN_DIR / name, folder / name)
    written = sorted(path for path in folder.iterdir() if path.is_file())
    if any(_sha256(path) in inputs for path in written):
        raise Refused("an export file matches a sample input")
    print(f"sample-export · files {len(written)} · outputs in ROADSTER_PRIVATE/submission/private-outputs")
    return 0


def _latest_reviews(path: Path) -> dict[str, ReviewStatus]:
    from roadster.ledger.repository import Repository

    if not path.is_file():
        return {}
    with Repository.open(path) as repository:
        return dict(repository.latest_reviews())


def _summary() -> int:
    record_path = RUN_DIR / RUN_RECORD
    findings_path = RUN_DIR / FINDINGS_FILE
    if not record_path.is_file() or not findings_path.is_file():
        raise Refused("no sample run recorded; run sample-run first")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    payload = json.loads(findings_path.read_text(encoding="utf-8"))
    findings = payload["findings"]
    latest = _latest_reviews(RUN_DIR / LEDGER_FILE)
    counts = record["counts"]
    verdicts = Counter(item["verdict"] for item in findings)
    severities = Counter(item["severity"] for item in findings)
    rules: dict[str, list[int]] = {}
    for item in findings:
        row = rules.setdefault(item["rule_id"], [0, 0, 0])
        row[0] += 1
        status = latest.get(item["id"])
        if status is not None:
            row[1] += 1
            row[2] += int(status == ReviewStatus.NOT_USEFUL)
    documents = counts["documents"]
    percent = 100.0 * counts["documents_read"] / documents if documents else 0.0

    print(
        f"sample-summary · mode {payload['mode']} · seconds {record['seconds']}"
        f" · findings {len(findings)}"
    )
    print("  verdicts " + " · ".join(f"{v.value} {verdicts[v.value]}" for v in Verdict))
    print("  severities " + " · ".join(f"{s.value} {severities[s.value]}" for s in Severity))
    print(
        f"  coverage {percent:.1f}% of documents read ({counts['documents_read']} of {documents})"
        f" · abstained {counts['documents_abstained']}"
    )
    print(
        f"  claims {counts['claims']} · empty {counts['claims_empty']}"
        f" · candidates {counts['candidates']}"
    )
    for rule_id in sorted(rules):
        total, reviewed, not_useful = rules[rule_id]
        rate = "n/a" if reviewed == 0 else f"{100.0 * not_useful / reviewed:.1f}%"
        print(
            f"  rule {rule_id} · findings {total} · reviewed {reviewed}"
            f" · not useful {not_useful} · rate {rate}"
        )
    return 0
