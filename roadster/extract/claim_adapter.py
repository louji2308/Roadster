"""Adapt local PDF word observations to C1 claims via an injected path resolver."""

from collections.abc import Callable, Iterator
from hashlib import sha256
from pathlib import Path

from contracts.models import Anchor, Basis, Claim, CoverageRecord, PdfLocation
from contracts.protocols import DocumentInput

from roadster.extract.pdf import extract_pdf
from roadster.ingest.inventory import inspect_document


class PdfClaimExtractor:
    def __init__(self, resolve: Callable[[DocumentInput], Path]) -> None:
        self._resolve = resolve
        self._coverage: list[CoverageRecord] = []

    def extract(self, doc: DocumentInput) -> Iterator[Claim]:
        try:
            path = self._resolve(doc)
            digest = inspect_document(path).sha256
            if digest.lower() != doc.sha256.lower():
                raise ValueError("document digest mismatch")
            result = extract_pdf(path)
            if inspect_document(path).sha256 != digest:
                raise ValueError("document changed during extraction")
        except (OSError, ValueError):
            self._coverage = [
                CoverageRecord(
                    rule_id="extraction", eligible=1, checked=0, unassessed=1, reviewed=0
                )
            ]
            return
        self._coverage = [result.coverage]
        for page in result.pages:
            for index, word in enumerate(page.words):
                key = f"{doc.id}\0{doc.revision}\0{digest}\0{page.number}\0{index}"
                claim_id = sha256(key.encode("utf-8")).hexdigest()
                yield Claim(
                    id=claim_id,
                    entity_type="pdf_word",
                    entity_key=claim_id,
                    attribute="literal",
                    literal=word.text,
                    value_text=word.text,
                    basis=Basis.UNKNOWN,
                    anchor=Anchor(
                        doc_id=doc.id,
                        revision=doc.revision,
                        location=PdfLocation(page=page.number, bbox=word.bbox),
                        extractor="pdfplumber",
                        confidence=0,
                    ),
                )

    def coverage(self) -> list[CoverageRecord]:
        return list(self._coverage)
