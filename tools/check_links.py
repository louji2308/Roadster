"""Check that relative markdown links in README.md and docs/ point to existing files (P6-12).

Scans README.md and docs/**/*.md, skipping docs/archive/ and fenced code blocks.
Prints each broken link as file:line target and exits 1 if any is broken.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "docs" / "archive"

INLINE = re.compile(r"\]\(\s*<?([^)<>]+?)>?(?:\s+\"[^\"]*\")?\s*\)")
REFERENCE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def markdown_files() -> list[Path]:
    files = [ROOT / "README.md"]
    files += sorted(p for p in (ROOT / "docs").rglob("*.md") if ARCHIVE not in p.parents)
    return files


def link_targets(line: str) -> list[str]:
    found = [m.group(1) for m in INLINE.finditer(line)]
    reference = REFERENCE.match(line)
    if reference:
        found.append(reference.group(1))
    return found


def local_path(target: str, source: Path) -> Path | None:
    if not target or target.startswith("#") or SCHEME.match(target):
        return None
    path = unquote(target.split("#", 1)[0].split("?", 1)[0])
    if not path:
        return None
    base = ROOT if path.startswith("/") else source.parent
    return (base / path.lstrip("/")).resolve()


def main() -> int:
    checked = 0
    broken: list[str] = []
    files = markdown_files()
    for source in files:
        in_fence = False
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), start=1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for target in link_targets(line):
                path = local_path(target, source)
                if path is None:
                    continue
                checked += 1
                if not path.exists():
                    broken.append(f"{source.relative_to(ROOT).as_posix()}:{number} {target}")

    for entry in broken:
        print(f"BROKEN {entry}")
    if broken:
        print(f"{len(broken)} broken link(s) in {len(files)} file(s), {checked} relative link(s) checked")
        return 1
    print(f"ok   {checked} relative link(s) checked in {len(files)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
