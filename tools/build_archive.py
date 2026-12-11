"""Build the submission source archive from HEAD and scan its entry names.

The archive is produced by ``git archive HEAD`` with exclusion pathspecs, so untracked
files and excluded paths are never read. The sanitisation scan inspects entry names and
sizes only; it never opens archive contents.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "submission"
ARCHIVE = OUT_DIR / "roadster-source.zip"
REPORT = OUT_DIR / "sanitisation-report.txt"
MAX_ENTRY_BYTES = 5 * 1024 * 1024
REVIEWED_LARGE = frozenset(
    {
        "docs/HTML Template.html",
        "docs/Figma Design Template.pdf",
    }
)

EXCLUDES = (
    "orchestration",
    "docs/source",
    "docs/sample",
    "docs/Architecture*.md",
    "submission/roadster-source.zip",
    "submission/sanitisation-report.txt",
    ".private",
    "Demo",
    "data/public",
    "artifacts",
    "ui/node_modules",
    "ui/dist",
    ".venv",
)

FORBIDDEN = (
    (re.compile(r"NH[0-9]"), "NH[0-9] identifier"),
    (re.compile(r"(^|/)Demo/"), "Demo/ path"),
    (re.compile(r"(^|/)\.private/"), ".private/ path"),
    (re.compile(r"(^|/)data/public/"), "data/public/ path"),
)


def _git(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True
    ).stdout


def _exclude_spec(pattern: str) -> str:
    kind = "glob" if "*" in pattern else "literal"
    return f":(exclude,{kind}){pattern}"


def build() -> Path:
    OUT_DIR.mkdir(exist_ok=True)
    if ARCHIVE.exists():
        ARCHIVE.unlink()
    pathspec = [".", *(_exclude_spec(p) for p in EXCLUDES)]
    _git("archive", "--format=zip", f"--output={ARCHIVE}", "HEAD", "--", *pathspec)
    return ARCHIVE


def scan(archive: Path) -> tuple[list[str], int, list[str]]:
    failures: list[str] = []
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
    for info in infos:
        name = info.filename
        for pattern, label in FORBIDDEN:
            if pattern.search(name):
                failures.append(f"{label}: {name}")
        if info.file_size > MAX_ENTRY_BYTES and name not in REVIEWED_LARGE:
            failures.append(f"over 5 MB ({info.file_size} bytes): {name}")
    return [i.filename for i in infos], sum(i.file_size for i in infos), failures


def write_report(archive: Path, names: list[str], total: int, failures: list[str]) -> None:
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    head = _git("rev-parse", "--short", "HEAD").decode().strip()
    verdict = "PASS" if not failures else "FAIL"
    lines = [
        "Roadster source archive — sanitisation scan (names and sizes only)",
        f"archive: submission/{archive.name}",
        f"source_commit: {head}",
        f"archive_bytes: {archive.stat().st_size}",
        f"archive_sha256: {digest}",
        f"entries: {len(names)}",
        f"uncompressed_bytes: {total}",
        f"excluded_prefixes: {', '.join(EXCLUDES)}",
        "checks: NH[0-9] names, Demo/ paths, .private/ paths, data/public/ paths, entries > 5 MB",
        f"findings: {len(failures)}",
        *(f"  - {f}" for f in failures),
        f"RESULT: {verdict}",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    archive = build()
    names, total, failures = scan(archive)
    write_report(archive, names, total, failures)
    print(REPORT.read_text(encoding="utf-8"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
