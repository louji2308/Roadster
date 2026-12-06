#!/usr/bin/env python3
"""Design-constitution linter for Roadster UI (AGENTS.md 11 / contract C5).

Bans, checked against source (not built output):
  R1  gradients
  R2  box-shadow / Tailwind shadow-* utilities
  R3  card/control border-radius below 16px
  R4  Electric Blue #4da2ff used as a CTA / link colour
  R5  Mint #55db9c used as a success/state colour (checkmark sticker only)
  R6  unitless line-height between 0.85 and 1.0 (display face must stay <= 0.85)
  R7  page max-width below 1280px
  R8  remote fonts or assets (CDN URLs)

Usage:
  python tools/design_lint.py [paths...]   # default: ui
  python tools/design_lint.py --selftest   # seeded positive/negative fixtures

Exit codes: 0 clean, 1 violations, 2 usage error.
"""

from __future__ import annotations

import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

SCAN_SUFFIXES = {".css", ".tsx", ".ts", ".html"}
SKIP_DIRS = {"node_modules", "dist", "build", ".git", "screenshots", "coverage"}

RULES = {
    "R1": "gradient fill",
    "R2": "box-shadow",
    "R3": "border-radius below 16px",
    "R4": "Electric Blue used as CTA/link colour",
    "R5": "Mint used as success/state colour",
    "R6": "display line-height above 0.85",
    "R7": "page max-width below 1280px",
    "R8": "remote font or asset",
}

COLOR_PROPS = {
    "color",
    "background",
    "background-color",
    "border-color",
    "outline-color",
    "fill",
    "stroke",
}

CTA_SELECTOR = re.compile(
    r"(?:^|[^a-z])(?:a|link|cta|btn|button|action)(?:[^a-z]|$)", re.I
)
GREEN_ALLOWED_SELECTOR = re.compile(
    r"checkmark|sticker--mint|swatch--mint|verdict-verified"
    r"|badge--verdict-verified",
    re.I,
)
PAGE_SELECTOR = re.compile(
    r"(?:^|[^a-z])(?:page|shell|container|layout|app|main|band)(?:[^a-z]|$)", re.I
)
BLUE_ALLOWED_SELECTOR = re.compile(r"swatch|sticker|decor|palette|tokens", re.I)

NUM_UNIT = re.compile(r"(-?\d*\.?\d+)\s*(px|rem|%)?", re.I)


@dataclass(frozen=True)
class Violation:
    path: str
    line: int
    rule: str
    message: str

    def render(self) -> str:
        return f"{self.path}:{self.line}: [{self.rule}] {self.message}"


def strip_css_comments(text: str) -> str:
    """Remove /* ... */ while preserving newlines so line numbers stay valid."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end == -1:
                block = text[i:]
                i = n
            else:
                block = text[i : end + 2]
                i = end + 2
            out.append("\n" * block.count("\n"))
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def radius_too_small(value: str) -> bool:
    for raw, unit in NUM_UNIT.findall(value):
        try:
            number = float(raw)
        except ValueError:
            continue
        unit = (unit or "").lower()
        if number <= 0:
            continue
        if unit == "%":
            continue  # circles / ellipses are allowed for stickers
        if unit == "rem":
            number *= 16
        elif unit == "":
            # unitless zero only is meaningful here; skip
            continue
        if number < 16:
            return True
    return False


def line_height_too_loose(value: str) -> bool:
    match = re.fullmatch(r"\s*(\d*\.?\d+)\s*", value)
    if not match:
        return False
    number = float(match.group(1))
    return 0.85 < number < 1.0


def find_selector(lines: list[str], index: int) -> str:
    """Best-effort selector for a declaration on `index` (0-based)."""
    for probe in range(index, max(-1, index - 8), -1):
        text = lines[probe].strip()
        if "{" in text:
            candidate = text.split("{", 1)[0]
            if candidate:
                return candidate
        if "}" in text:
            break
    return lines[index].split(":", 1)[0]


def scan_css(path: Path, text: str) -> list[Violation]:
    text = strip_css_comments(text)
    lines = text.splitlines()
    found: list[Violation] = []
    for index, line in enumerate(lines):
        lineno = index + 1
        selector = find_selector(lines, index)
        stripped = line.strip()

        for match in re.finditer(r"\b(?:linear|radial|conic)-gradient\s*\(", line):
            found.append(
                Violation(str(path), lineno, "R1", f"gradient in {match.group(0)}")
            )

        if re.search(r"\bbox-shadow\s*:", line) or re.search(r"boxShadow\s*:", line):
            found.append(Violation(str(path), lineno, "R2", "box-shadow is banned"))

        radius = re.search(r"border-radius\s*:\s*([^;]+);?", line)
        if radius and radius_too_small(radius.group(1)):
            found.append(
                Violation(
                    str(path),
                    lineno,
                    "R3",
                    f"border-radius {radius.group(1).strip()} < 16px",
                )
            )

        page_max = re.search(r"max-width\s*:\s*(\d+(?:\.\d+)?)px", line)
        too_narrow = page_max and float(page_max.group(1)) < 1280
        if too_narrow and PAGE_SELECTOR.search(selector):
            found.append(
                Violation(
                    str(path),
                    lineno,
                    "R7",
                    f"page max-width {page_max.group(1)}px < 1280px",
                )
            )

        token_max = re.search(r"--page-max-width\s*:\s*(\d+(?:\.\d+)?)px", line)
        if token_max and float(token_max.group(1)) < 1280:
            found.append(
                Violation(
                    str(path),
                    lineno,
                    "R7",
                    f"--page-max-width {token_max.group(1)}px < 1280px",
                )
            )

        line_height = re.search(r"line-height\s*:\s*([^;]+);?", line)
        if line_height and line_height_too_loose(line_height.group(1)):
            found.append(
                Violation(
                    str(path),
                    lineno,
                    "R6",
                    f"line-height {line_height.group(1).strip()} is above 0.85",
                )
            )

        prop_match = re.match(
            r"\s*([a-zA-Z-]+)\s*:\s*([^;]+);?", stripped.split("{", 1)[-1]
        )
        if prop_match:
            prop, value = prop_match.group(1).lower(), prop_match.group(2)
            if prop in COLOR_PROPS:
                is_blue = "#4da2ff" in value.lower() or "var(--sticker-blue)" in value
                if (
                    is_blue
                    and not BLUE_ALLOWED_SELECTOR.search(selector)
                    and CTA_SELECTOR.search(selector)
                ):
                    found.append(
                        Violation(
                            str(path), lineno, "R4", "Electric Blue on a CTA/link"
                        )
                    )
                is_mint = "#55db9c" in value.lower() or "var(--sticker-mint)" in value
                if is_mint and not GREEN_ALLOWED_SELECTOR.search(selector):
                    found.append(
                        Violation(
                            str(path),
                            lineno,
                            "R5",
                            "Mint as a state colour (checkmark only)",
                        )
                    )

        if re.search(r"@import\s+url\(\s*['\"]?https?:", line) or re.search(
            r"url\(\s*['\"]?https?:", line
        ):
            found.append(Violation(str(path), lineno, "R8", "remote asset/font URL"))
        if re.search(r"fonts\.googleapis\.com|fonts\.gstatic\.com", line, re.I):
            found.append(Violation(str(path), lineno, "R8", "remote font host"))
    return found


def scan_markup(path: Path, text: str) -> list[Violation]:
    found: list[Violation] = []
    for index, line in enumerate(text.splitlines()):
        lineno = index + 1
        for match in re.finditer(r"\b(?:linear|radial|conic)-gradient\s*\(", line):
            found.append(
                Violation(str(path), lineno, "R1", f"gradient in {match.group(0)}")
            )
        if re.search(r"\bbox-shadow\s*:|\bboxShadow\s*:", line):
            found.append(Violation(str(path), lineno, "R2", "box-shadow is banned"))
        if re.search(r"\bshadow-(?:sm|md|lg|xl|2xl|inner|\[)", line):
            found.append(Violation(str(path), lineno, "R2", "Tailwind shadow utility"))
        if re.search(r"\brounded(?:-(?:sm|md|lg|xl|none)\b|(?=[\"'\s]))", line):
            found.append(
                Violation(str(path), lineno, "R3", "Tailwind radius below 16px")
            )
        allowed = BLUE_ALLOWED_SELECTOR.search(line) is not None
        if not allowed and re.search(
            r"(?:text|bg|border|fill|stroke)-\[#4da2ff\]", line, re.I
        ):
            found.append(
                Violation(str(path), lineno, "R4", "Electric Blue on a control/link")
            )
        if not allowed and re.search(
            r"(?:text|bg|border|fill|stroke)-\[#55db9c\]", line, re.I
        ):
            found.append(
                Violation(
                    str(path), lineno, "R5", "Mint as a state colour (checkmark only)"
                )
            )
        if re.search(r"\bleading-\[0\.(?:8[6-9]|9\d*)\]", line):
            found.append(
                Violation(
                    str(path), lineno, "R6", "Tailwind display line-height above 0.85"
                )
            )
        max_w = re.search(r"max-w-\[(\d+)px\]", line)
        if max_w and PAGE_SELECTOR.search(line) and int(max_w.group(1)) < 1280:
            found.append(
                Violation(
                    str(path),
                    lineno,
                    "R7",
                    f"page max-width {max_w.group(1)}px < 1280px",
                )
            )
        if re.search(r"(?:href|src)\s*=\s*[\"']https?://", line, re.I):
            found.append(Violation(str(path), lineno, "R8", "remote asset/font URL"))
        if re.search(r"fonts\.googleapis\.com|fonts\.gstatic\.com", line, re.I):
            found.append(Violation(str(path), lineno, "R8", "remote font host"))
    return found


def iter_files(paths: list[Path]):
    for path in paths:
        if path.is_file():
            if path.suffix.lower() in SCAN_SUFFIXES:
                yield path
            continue
        for child in sorted(path.rglob("*")):
            if any(part in SKIP_DIRS for part in child.parts):
                continue
            if child.is_file() and child.suffix.lower() in SCAN_SUFFIXES:
                yield child


def scan(paths: list[Path]) -> list[Violation]:
    violations: list[Violation] = []
    for file_path in iter_files(paths):
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if file_path.suffix.lower() == ".css":
            violations.extend(scan_css(file_path, text))
        else:
            violations.extend(scan_markup(file_path, text))
    return violations


BAD_FIXTURE = """
.cta { background: #4da2ff; }
.status-ok { background: #55db9c; }
.card { border-radius: 12px; }
.hero { background: linear-gradient(#ffffff, #000000); }
.panel { box-shadow: 0 1px 2px #000; }
.display { line-height: 0.9; }
.page { max-width: 1100px; }
@import url(https://fonts.googleapis.com/css2?family=Inter);
"""

GOOD_FIXTURE = """
:root { --sticker-blue: #4da2ff; --sticker-mint: #55db9c; }
.btn--filled { background: #000000; color: #ffffff; }
.checkmark { background: #55db9c; }
.swatch--blue { background: #4da2ff; }
.card { border-radius: 28px; }
.pill { border-radius: 1600px; }
.sticker { border-radius: 50%; }
.display { line-height: 0.78; }
.page { max-width: 1440px; }
:root { --page-max-width: 1440px; }
"""


def selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="design-lint-") as tmp:
        root = Path(tmp)
        bad = root / "bad.css"
        good = root / "good.css"
        bad.write_text(BAD_FIXTURE, encoding="utf-8")
        good.write_text(GOOD_FIXTURE, encoding="utf-8")

        bad_found = scan([bad])
        good_found = scan([good])

        expected = set(RULES)
        seen = {violation.rule for violation in bad_found}
        failures: list[str] = []
        missing = expected - seen
        if missing:
            failures.append(
                f"seeded fixture missed rules: {', '.join(sorted(missing))}"
            )
        if good_found:
            for violation in good_found:
                failures.append(f"clean fixture false positive: {violation.render()}")

    if failures:
        print("design_lint selftest: FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(
        "design_lint selftest: PASS "
        f"({len(expected)} rules detected, clean fixture silent)"
    )
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()

    targets = [arg for arg in argv if not arg.startswith("-")]
    if not targets:
        targets = ["ui"]
    paths = [Path(target) for target in targets]
    missing = [path for path in paths if not path.exists()]
    if missing:
        not_found = ", ".join(str(path) for path in missing)
        print(f"design_lint: path not found: {not_found}", file=sys.stderr)
        return 2

    violations = scan(paths)
    if not violations:
        files = len(list(iter_files(paths)))
        print(f"design_lint: clean ({files} file(s) scanned)")
        return 0

    for violation in violations:
        print(violation.render())
    files_with = len({violation.path for violation in violations})
    print(f"design_lint: {len(violations)} violation(s) in {files_with} file(s)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
