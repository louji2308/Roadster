"""Enforce lane path ownership from the phase plan.

Usage:
  tools/scope_check.py [--lane L0A] [--base origin/main] [--plan PATH] [--paths PATH ...]

The lane ownership table lives in ``orchestration/plans/P<phase>.plan.md`` (column
``owns``). Shared paths that every worker may touch are listed in COMMON_PATHS.
Exit codes: 0 in scope, 1 out of scope, 2 usage/configuration error.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Paths any worker may touch: tests for own logic, the one-page module doc, the phase
# report (docs/reports/P<N>/), and the lockfiles that regenerate from whichever
# dependency manifest the lane owns.
COMMON_PATHS = (
    "tests/**",
    "docs/modules/**",
    "docs/reports/**",
    "LICENSES.csv",
    "README.md",
    "uv.lock",
    "pnpm-lock.yaml",
)


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    out = ["^"]
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == "*":
            if pattern[index : index + 2] == "**":
                out.append(".*")
                index += 2
                continue
            out.append("[^/]*")
        elif char == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(char))
        index += 1
    out.append("$")
    return re.compile("".join(out))


def matches(path: str, patterns: list[str]) -> bool:
    return any(glob_to_regex(p).match(path) for p in patterns)


def lane_from_branch(branch: str) -> str | None:
    match = re.match(r"^p\d+/(L[0-9A-Z]+)-", branch)
    return match.group(1) if match else None


def plan_row(plan_path: Path, lane: str) -> str:
    for line in plan_path.read_text(encoding="utf-8").splitlines():
        if re.match(rf"^\|\s*{re.escape(lane)}\s*\|", line):
            return line
    raise SystemExit(f"ERROR: lane {lane} not found in {plan_path}")


def expand_braces(pattern: str) -> list[str]:
    match = re.search(r"\{([^{}]+)\}", pattern)
    if not match:
        return [pattern]
    head, tail = pattern[: match.start()], pattern[match.end() :]
    return [
        expanded
        for option in match.group(1).split(",")
        for expanded in expand_braces(f"{head}{option.strip()}{tail}")
    ]


def owned_patterns(plan_path: Path, lane: str) -> tuple[list[str], list[str]]:
    """Return (owned globs, excluded globs) for a lane from the plan table."""
    cells = plan_row(plan_path, lane).split("|")
    if len(cells) < 5:
        raise SystemExit(f"ERROR: malformed plan row for {lane}")
    owns = cells[4]
    patterns = [
        expanded for raw in re.findall(r"`([^`]+)`", owns) for expanded in expand_braces(raw)
    ]
    if not patterns:
        raise SystemExit(f"ERROR: no backticked paths in owns column for {lane}")

    exclusions: list[str] = []
    left, separator, right = owns.partition("except")
    if separator:
        base = re.findall(r"`([^`]+)`", left)[-1]
        prefix = base.split("*")[0].rsplit("/", 1)[0]
        for token in re.split(r"[/\s,]+", right.strip()):
            if token:
                exclusions.append(f"{prefix}/{token}*")
    return patterns, exclusions


def changed_paths(base: str) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=ACMR", f"{base}...HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(f"ERROR: git diff against {base} failed: {result.stderr.strip()}")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check branch changes against lane ownership")
    parser.add_argument("--lane", help="lane id (default: derived from branch name)")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--plan", type=Path, help="phase plan path")
    parser.add_argument("--paths", nargs="*", help="check these paths instead of the diff")
    args = parser.parse_args(argv)

    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    lane = args.lane or lane_from_branch(branch)
    if not lane:
        print("ERROR: cannot derive lane; pass --lane", file=sys.stderr)
        return 2

    if args.plan:
        plan_path = args.plan if args.plan.is_absolute() else ROOT / args.plan
    else:
        phase = re.match(r"^(p\d+)/", branch)
        plan_name = f"{phase.group(1).upper()}.plan.md" if phase else "P0.plan.md"
        plan_path = ROOT / "orchestration" / "plans" / plan_name
    if not plan_path.is_file():
        print(f"ERROR: plan not found: {plan_path}", file=sys.stderr)
        return 2

    owned, excluded = owned_patterns(plan_path, lane)
    allowed = owned + list(COMMON_PATHS)
    paths = args.paths if args.paths is not None else changed_paths(args.base)

    violations = [p for p in paths if not matches(p, allowed)]
    excluded_hits = [p for p in paths if matches(p, excluded)]

    for path in excluded_hits:
        print(f"OUT-OF-LANE (excluded path) {path}")
    for path in violations:
        print(f"OUT-OF-LANE {path}")

    if excluded_hits or violations:
        print(f"\n{lane} owns: {', '.join(owned)}")
        return 1
    print(f"scope ok: {len(paths)} path(s) within {lane}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
