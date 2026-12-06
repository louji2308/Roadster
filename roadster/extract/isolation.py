"""Run one PDF extraction in a time-limited, socket-guarded child process."""

import json
import os
import subprocess
import sys
from pathlib import Path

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
    return Word(text=raw["text"], page=raw["page"], bbox=tuple(raw["bbox"]))


def _cell(raw: dict) -> Cell:
    return Cell(
        row=raw["row"],
        column=raw["column"],
        text=raw["text"],
        bbox=tuple(raw["bbox"]),
        row_span=raw["row_span"],
        column_span=raw["column_span"],
    )


def extract_pdf_isolated(path: Path) -> PdfResult:
    try:
        timeout = float(os.environ.get("ROADSTER_PARSE_TIMEOUT", "120"))
        if not 0 < timeout < float("inf"):
            return _unreadable()
        process = subprocess.run(
            [sys.executable, "-m", "roadster.extract.worker"],
            input=json.dumps({"path": str(path)}),
            capture_output=True,
            text=True,
            timeout=timeout,
            env=worker_environment(),
            check=False,
        )
        if process.returncode != 0:
            return _unreadable()
        payload = json.loads(process.stdout)
        pages = []
        for page in payload["pages"]:
            pages.append(
                Page(
                    number=page["number"],
                    kind=page["kind"],
                    words=tuple(_word(word) for word in page["words"]),
                    characters=tuple(_word(char) for char in page["characters"]),
                    tables=tuple(
                        Table(cells=tuple(_cell(cell) for cell in table["cells"]))
                        for table in page["tables"]
                    ),
                )
            )
        return PdfResult(
            pages=tuple(pages),
            coverage=CoverageRecord.model_validate(payload["coverage"]),
            error=payload["error"],
        )
    except Exception:
        return _unreadable()
