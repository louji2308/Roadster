"""Suggest a document type from the title text of an unmatched file (P10-02).

This runs only on files whose name matched no type pattern (`classify.document_type` gave OTHER). It
reads the first page's text layer, never the whole file, and returns a suggestion. It never sets a
type: the officer confirms it (PLAN D-09), and an officer-confirmed type is never replaced here.

A suggestion needs exactly one type's title phrase on the page. Two or none gives no suggestion,
with the reason recorded, so an ambiguous title stays OTHER.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from contracts.models import DocType

# Title phrases, matched case-insensitively on the first page. Each phrase names exactly one type.
# Adding a phrase is a reviewed change: it must be a title that only that type carries.
TITLE_PHRASES: dict[DocType, tuple[re.Pattern[str], ...]] = {
    DocType.REPORT: (re.compile(r"detailed\s+project\s+report", re.I),),
    DocType.SCHEDULE_SET: (re.compile(r"schedules\s*\(\s*a\s*,\s*b\s*,\s*c", re.I),),
    DocType.SCHEDULE_A: (re.compile(r"\bschedule\s+a\b(?!\s*,)", re.I),),
    DocType.SCHEDULE_B: (re.compile(r"\bschedule\s+b\b(?!\s*,)", re.I),),
    DocType.SCHEDULE_C: (re.compile(r"\bschedule\s+c\b(?!\s*,)", re.I),),
    DocType.SCHEDULE_D: (re.compile(r"\bschedule\s+d\b(?!\s*,)", re.I),),
}


@dataclass(frozen=True)
class TypeSuggestion:
    suggested: DocType | None
    reason: str


def first_page_text(path: Path) -> str:
    """Text of page 1 only. The page tree is not walked past the first page, which is the cost of
    ``document.pages`` on a large PDF (about 3 ms per page)."""
    from pdfminer.pdfpage import PDFPage
    from pdfplumber.page import Page

    with pdfplumber.open(path) as document:
        first = next(iter(PDFPage.create_pages(document.doc)), None)
        if first is None:
            return ""
        return Page(document, first, page_number=1, initial_doctop=0).extract_text() or ""


def suggest_from_text(text: str) -> TypeSuggestion:
    matches = [
        doc_type
        for doc_type, patterns in TITLE_PHRASES.items()
        if any(pattern.search(text) for pattern in patterns)
    ]
    if len(matches) == 1:
        return TypeSuggestion(matches[0], f"title phrase for {matches[0].value} on page 1")
    if not matches:
        return TypeSuggestion(None, "no known title phrase on page 1; stays OTHER")
    names = ", ".join(sorted(item.value for item in matches))
    return TypeSuggestion(None, f"title matches more than one type ({names}); stays OTHER")


def suggest_type(path: Path) -> TypeSuggestion:
    if path.suffix.lower() != ".pdf":
        return TypeSuggestion(None, "not a PDF; no content suggestion")
    try:
        text = first_page_text(path)
    except Exception as exc:  # a damaged file gives no suggestion, never a crash
        return TypeSuggestion(None, f"page 1 unreadable ({type(exc).__name__}); stays OTHER")
    return suggest_from_text(text)
