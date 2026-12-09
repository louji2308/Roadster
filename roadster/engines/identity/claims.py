"""Turn project-code mentions into C1 claims (entity type ``project_identity``).

Only the first mention per document is kept. ``entity_key`` carries the document type so
the engine can tell schedules (rules of record) from other documents.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, PdfLocation, SheetLocation

from roadster.extract.pdf import Page
from roadster.ledger.confidence import EXACT_TEXT

ENTITY_TYPE = "project_identity"
CODE = re.compile(r"\bNH-\d{3}\b")


def _claim(doc_id: str, revision: str, doc_type: str, code: str, location, extractor: str) -> Claim:
    claim_id = sha256(
        "\0".join([doc_id, revision, ENTITY_TYPE, doc_type, "project_code"]).encode("utf-8")
    ).hexdigest()
    return Claim(
        id=claim_id,
        entity_type=ENTITY_TYPE,
        entity_key=doc_type,
        attribute="project_code",
        literal=code,
        value_text=code,
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id=doc_id,
            revision=revision,
            location=location,
            extractor=extractor,
            confidence=EXACT_TEXT,
        ),
    )


def claims_from_pdf_pages(
    doc_id: str, revision: str, doc_type: str, pages: Iterable[Page]
) -> list[Claim]:
    for page in pages:
        for word in page.words:
            match = CODE.search(word.text)
            if match:
                location = PdfLocation(page=page.number, bbox=word.bbox)
                return [_claim(doc_id, revision, doc_type, match.group(0), location, "pdfplumber")]
    return []


def claims_from_slides(
    doc_id: str, revision: str, doc_type: str, slides: Iterable[dict[str, object]]
) -> list[Claim]:
    for item in slides:
        text = str(item.get("text", ""))
        match = CODE.search(text)
        if match:
            location = SheetLocation(sheet=f"slide {item.get('slide')}", cell="text")
            return [_claim(doc_id, revision, doc_type, match.group(0), location, "python-pptx")]
    return []
