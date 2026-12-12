"""P4-03: every font family the UI uses is bundled with the product, never fetched."""

from __future__ import annotations

import json
import re
from pathlib import Path

UI = Path(__file__).resolve().parents[2] / "ui"
DOCUMENTED = {
    "Bowlby One",
    "Hanken Grotesk",
    "IBM Plex Mono",
    "Happy Monkey",
    "Lilita One",
    "Inter",
}
_FAMILY = re.compile(r"font-family:\s*([^;]+);")
_PACKAGE_NAMES = {
    "bowlby-one": "Bowlby One",
    "hanken-grotesk": "Hanken Grotesk",
    "ibm-plex-mono": "IBM Plex Mono",
    "happy-monkey": "Happy Monkey",
    "inter": "Inter",
}
_GENERIC = {"sans-serif", "serif", "monospace", "system-ui", "Arial"}
_LOCAL_FACE = re.compile(r"font-family:\s*'([^']+)'")


def _sources() -> list[Path]:
    return [
        path
        for path in (UI / "src").rglob("*")
        if path.suffix in {".css", ".ts", ".tsx"} and path.is_file()
    ]


def _used_families() -> set[str]:
    used: set[str] = set()
    for path in _sources():
        text = path.read_text(encoding="utf-8")
        for match in _FAMILY.finditer(text):
            for family in match.group(1).split(","):
                name = family.strip().strip("'\"")
                if name in DOCUMENTED:
                    used.add(name)
    return used


def _bundled_families() -> set[str]:
    package = json.loads((UI / "package.json").read_text(encoding="utf-8"))
    dependencies = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    bundled = {
        _PACKAGE_NAMES[name.removeprefix("@fontsource/")]
        for name in dependencies
        if name.startswith("@fontsource/")
    }
    for stylesheet in (UI / "src" / "design").glob("*.css"):
        text = stylesheet.read_text(encoding="utf-8")
        if "@font-face" in text:
            bundled.update(_LOCAL_FACE.findall(text))
    return bundled


def test_every_used_family_is_bundled_locally() -> None:
    used = _used_families()
    assert used, "no font families were found in the UI sources"
    assert used <= _bundled_families()


def test_the_count_matches_the_documented_six() -> None:
    assert _bundled_families() == DOCUMENTED


def test_the_documented_template_gap_is_two_faces() -> None:
    template = (Path(__file__).resolve().parents[2] / "docs" / "HTML Template.html").read_text(
        encoding="utf-8"
    )
    named = {
        family.strip().strip("'\"")
        for clause in re.findall(r"font-family:\s*([^;\"}]+)", template)
        for family in clause.split(",")
    }
    named = {name for name in named if name and not name.startswith("var(")}
    named -= _GENERIC
    assert {"Abril Fatface", "Caladea"} <= named
    assert named - DOCUMENTED == {"Abril Fatface", "Caladea"}
