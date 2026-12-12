"""Title-block field extraction from a drawing's text layer.

Extracts labelled fields (drawing number, title, revision, date, scale, chainage
range, sheet n of N) using label patterns. Returns a dict of field -> value text;
missing fields are absent. No geometric understanding is claimed.
"""

from __future__ import annotations

import re

_LABELS = {
    "drawing_number": re.compile(r"\bDrawing\s*No\.?\s*[:\-]?\s*(?P<v>[A-Za-z0-9][A-Za-z0-9.\-/]*)", re.I),
    "revision": re.compile(r"\bRev(?:ision)?\.?\s*[:\-]?\s*(?P<v>[A-Za-z0-9]+)", re.I),
    "scale": re.compile(r"\bScale\s*[:\-]?\s*(?P<v>1\s*:\s*\d+|NTS)", re.I),
    "sheet": re.compile(r"\bSheet\s*(?P<v>\d+\s*of\s*\d+)", re.I),
    "chainage_range": re.compile(r"\bCh(?:ainage)?\.?\s*(?P<v>\d+\s*\+\s*\d+\s*(?:to|-)\s*\d+\s*\+\s*\d+)", re.I),
}


def extract_title_block(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for field, pattern in _LABELS.items():
        match = pattern.search(text or "")
        if match:
            out[field] = match.group("v").strip()
    # title: text after "Title" label up to newline
    title_match = re.search(r"\bTitle\s*[:\-]?\s*(?P<v>.{3,80})", text or "", re.I)
    if title_match:
        out.setdefault("title", title_match.group("v").split("\n")[0].strip())
    return out
