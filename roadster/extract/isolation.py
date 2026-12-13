"""Run one PDF extraction in a time-limited, socket-guarded child process."""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from contracts.models import CoverageRecord

from roadster.extract.pdf import Cell, Page, PdfResult, Table, Word


def worker_environment() -> dict[str, str]:
    return {key: value for key, value in os.environ.items() if not key.lower().endswith("_proxy")}


def _unreadable() -> PdfResult:
    return PdfResult(
        pages=(),
        coverage=CoverageRecord(
            rule_id="extraction", eligible=1, checked=0, unassessed=1, reviewed=0
        ),
        error="UNREADABLE",
    )


def _word(raw: dict) -> Word:
    return Word(raw["text"], raw["page"], tuple(raw["bbox"]), float(raw.get("size", 0.0)))


def _cell(raw: dict) -> Cell:
    return Cell(
        raw["row"],
        raw["column"],
        raw["text"],
        tuple(raw["bbox"]),
        raw["row_span"],
        raw["column_span"],
    )


def _request(
    path: Path, kind: str, pages: list[int] | None = None, *, stitch: bool = True
) -> dict[str, Any]:
    timeout = float(os.environ.get("ROADSTER_PARSE_TIMEOUT", "900"))
    if not 0 < timeout < float("inf"):
        raise ValueError("invalid parser timeout")
    request: dict[str, Any] = {"path": str(path), "kind": kind}
    if pages is not None:
        request["pages"] = list(pages)
    if not stitch:
        request["stitch"] = False
    process = subprocess.run(
        [sys.executable, "-m", "roadster.extract.worker"],
        input=json.dumps(request),
        capture_output=True,
        text=True,
        timeout=timeout,
        env=worker_environment(),
        check=False,
    )
    if process.returncode != 0:
        raise ValueError("parser worker failed")
    payload = json.loads(process.stdout)
    if not isinstance(payload, dict):
        raise ValueError("invalid parser response")
    return payload


PAGE_KEYS = (
    "number",
    "kind",
    "words",
    "characters",
    "tables",
    "width",
    "height",
    "rotation",
    "font_sizes",
    "image_area",
    "line_count",
    "rect_count",
    "failed",
    "ocr",
    "ocr_engine",
    "second_words",
    "ocr_errors",
)


def stored_page(raw: dict[str, Any]) -> dict[str, Any]:
    """The part of a transported page that `page_from_payload` reads, ready to be stored as it is.

    Storing the transported dictionaries directly skips building a `Page` and copying it back into
    dictionaries for every page, work the parent process would do one page at a time.
    """
    return {key: raw[key] for key in PAGE_KEYS if key in raw}


def page_from_payload(raw: dict[str, Any]) -> Page:
    """Rebuild one page from its stored or transported artifact."""
    return Page(
        number=raw["number"],
        kind=raw["kind"],
        words=tuple(_word(word) for word in raw["words"]),
        characters=tuple(_word(char) for char in raw["characters"]),
        tables=tuple(
            Table(
                cells=tuple(_cell(cell) for cell in table["cells"]),
                inferred=bool(table.get("inferred", False)),
            )
            for table in raw["tables"]
        ),
        width=float(raw.get("width", 0.0)),
        height=float(raw.get("height", 0.0)),
        rotation=int(raw.get("rotation", 0)),
        font_sizes=tuple(float(size) for size in raw.get("font_sizes", ())),
        image_area=float(raw.get("image_area", 0.0)),
        line_count=int(raw.get("line_count", 0)),
        rect_count=int(raw.get("rect_count", 0)),
        failed=bool(raw.get("failed", False)),
        ocr=bool(raw.get("ocr", False)),
        ocr_engine=str(raw.get("ocr_engine", "")),
        second_words=tuple(_word(word) for word in raw.get("second_words", ())),
        ocr_errors=tuple(str(error) for error in raw.get("ocr_errors", ())),
    )


def read_pages_isolated(path: Path, pages: list[int] | None) -> tuple[list[dict[str, Any]], str | None]:
    """The pages of one chunk as transported dictionaries, unstitched, and the error if any."""
    payload = _request(path, "pdf", pages, stitch=False)
    return list(payload["pages"]), payload["error"]


def count_pages_isolated(path: Path) -> int | None:
    """The page count of a PDF, read in a child process; None when it cannot be read."""
    try:
        count = _request(path, "pagecount")["pages"]
    except Exception:
        return None
    return count if isinstance(count, int) and count >= 0 else None


def extract_pdf_isolated(path: Path, pages: list[int] | None = None) -> PdfResult:
    try:
        payload = _request(path, "pdf", pages)
        return PdfResult(
            pages=tuple(page_from_payload(page) for page in payload["pages"]),
            coverage=CoverageRecord.model_validate(payload["coverage"]),
            error=payload["error"],
        )
    except Exception:
        return _unreadable()


@dataclass(frozen=True)
class IsolatedDocument:
    items: tuple[dict[str, Any], ...]
    error: str | None = None


def extract_document_isolated(path: Path) -> IsolatedDocument:
    kind = path.suffix.lower().removeprefix(".")
    if kind not in {"xlsx", "xls", "csv", "ods", "kmz", "pptx"}:
        return IsolatedDocument(items=(), error="UNREADABLE")
    try:
        payload = _request(path, kind)
        items = payload["items"]
        if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
            raise ValueError("invalid parser response")
        return IsolatedDocument(items=tuple(items))
    except Exception:
        return IsolatedDocument(items=(), error="UNREADABLE")


def recon_document_isolated(path: Path) -> dict[str, int] | None:
    try:
        counts = _request(path, "recon")["counts"]
        expected = {"pdf_pages", "text_pages", "ruled_tables", "sheets", "formulas", "errors"}
        if not isinstance(counts, dict) or set(counts) != expected:
            return None
        if any(not isinstance(value, int) or value < 0 for value in counts.values()):
            return None
        return counts
    except Exception:
        return None
