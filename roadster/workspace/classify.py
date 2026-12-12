"""Which files the pipeline reads, and what kind of DPR document a readable file looks like.

Only PDF, XLSX, KMZ and PPTX are read. Other document formats are recorded as unsupported and
other files as not documents, so the coverage shows them rather than dropping them. The document
type comes from the file name; a file whose name matches nothing is read as OTHER.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from contracts.models import DocType

READABLE_SUFFIXES = frozenset({".pdf", ".xlsx", ".xls", ".csv", ".ods", ".docx", ".kmz", ".pptx"})
UNSUPPORTED_SUFFIXES = frozenset({".dwg", ".dxf"})
PACKAGE_MANIFEST_NAME = "manifest.json"

READABLE = "READABLE"
UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
NOT_A_DOCUMENT = "NOT_A_DOCUMENT"
PACKAGE_MANIFEST = "PACKAGE_MANIFEST"

_NAME_RULES: tuple[tuple[re.Pattern[str], DocType], ...] = (
    (re.compile(r"\bschedule a\b"), DocType.SCHEDULE_A),
    (re.compile(r"\bschedule b\b"), DocType.SCHEDULE_B),
    (re.compile(r"\bschedule c\b"), DocType.SCHEDULE_C),
    (re.compile(r"\bschedule d\b"), DocType.SCHEDULE_D),
    (re.compile(r"\btcs\b"), DocType.TCS_SCHEDULE),
    (re.compile(r"\bdrawing|\bgeneral arrangement\b|\bbr \d"), DocType.DRAWING),
    (re.compile(r"\bcurve"), DocType.CURVE_WORKBOOK),
    (re.compile(r"\bboq\b|\bcost\b|\bestimate"), DocType.COST_WORKBOOK),
    (re.compile(r"\breport\b|\bdpr\b"), DocType.REPORT),
)


def classify(relative: str) -> tuple[str, str | None]:
    """Return (status, reason) for one package file, judged from its relative path only."""
    suffix = PurePosixPath(relative).suffix.lower()
    if relative == PACKAGE_MANIFEST_NAME:
        return PACKAGE_MANIFEST, None
    if suffix in READABLE_SUFFIXES:
        return READABLE, None
    if suffix in UNSUPPORTED_SUFFIXES:
        return UNSUPPORTED_FORMAT, f"{suffix} files are not read by the pipeline yet"
    label = suffix or "extensionless"
    return NOT_A_DOCUMENT, f"{label} files are not DPR documents the pipeline reads"


def document_type(relative: str) -> DocType:
    """Guess the DocType of a readable file from its name; OTHER when nothing matches."""
    suffix = PurePosixPath(relative).suffix.lower()
    if suffix == ".kmz":
        return DocType.KMZ
    if suffix == ".pptx":
        return DocType.SLIDES
    stem = PurePosixPath(relative).stem.lower()
    name = re.sub(r"[^a-z0-9]+", " ", stem).strip()
    for pattern, doc_type in _NAME_RULES:
        if pattern.search(name):
            return doc_type
    return DocType.OTHER
