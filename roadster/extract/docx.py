"""Read a .docx document into the same Page shape as a PDF (text only)."""

from __future__ import annotations

from pathlib import Path

from contracts.models import CoverageRecord
from docx import Document as DocxDocument

from roadster.extract.pdf import Page, PdfResult, Word


def extract_docx(path: Path) -> PdfResult:
    document = DocxDocument(str(path))
    words: list[Word] = []
    for paragraph in document.paragraphs:
        for token in paragraph.text.split():
            words.append(Word(text=token, page=1, bbox=(0.0, 0.0, 0.0, 0.0), size=0.0))
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for token in cell.text.split():
                    words.append(Word(text=token, page=1, bbox=(0.0, 0.0, 0.0, 0.0), size=0.0))
    page = Page(
        number=1,
        words=tuple(words),
        kind="text" if words else "unreadable",
        tables=(),
        characters=tuple(words),
        width=0.0,
        height=0.0,
    )
    return PdfResult(
        pages=(page,),
        coverage=CoverageRecord(rule_id="extraction", eligible=1, checked=1, unassessed=0, reviewed=0),
        error=None,
    )
