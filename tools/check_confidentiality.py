"""Path-only check of the Strict Mode S ignore policy.

Uses `git check-ignore --no-index` so no file needs to exist and no content is read.
Exit 0 when every private path is ignored and no source path is accidentally ignored.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MUST_BE_IGNORED = (
    ".private/blocklist.txt",
    ".private/runs/2026-12-06/report.json",
    "submission/private-outputs/accuracy-card.pdf",
    "Demo/NH-000/sample.pdf",
    "Demo/NH-000/extracted.txt",
    "data/public/nhai-schedule-r18.xlsx",
    "artifacts/generated/model.bin",
    ".venv/pyvenv.cfg",
    "node_modules/example/index.js",
    ".env",
)

MUST_BE_TRACKED = (
    "contracts/models.py",
    "contracts/openapi.yaml",
    "roadster/cli.py",
    "docs/IMPLEMENTATION_PLAN.md",
    "tools/orch.sh",
)


def is_ignored(path: str) -> bool:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", path],
        cwd=ROOT,
        check=False,
    )
    return result.returncode == 0


def main() -> int:
    problems = 0
    for path in MUST_BE_IGNORED:
        if not is_ignored(path):
            print(f"FAIL not ignored: {path}")
            problems += 1
    for path in MUST_BE_TRACKED:
        if is_ignored(path):
            print(f"FAIL ignored but must be tracked: {path}")
            problems += 1
    if problems:
        print(f"\n{problems} ignore-policy problem(s) — fix .gitignore")
        return 1
    print(
        f"ok   {len(MUST_BE_IGNORED)} private paths ignored, "
        f"{len(MUST_BE_TRACKED)} source paths tracked"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
