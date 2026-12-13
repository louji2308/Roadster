"""Adapt local PDF table cells to C1 claims via an injected path resolver."""

from collections.abc import Callable, Iterator
from hashlib import sha256
from pathlib import Path

from contracts.models import Anchor, Basis, Claim, CoverageRecord, EmptyState, PdfLocation
from contracts.protocols import DocumentInput

from roadster.extract.isolation import extract_pdf_isolated
from roadster.ingest.inventory import inspect_document
from roadster.ledger.confidence import INFERRED_GRID, table_confidence

EXTRACTOR = "pdfplumber"


class PdfClaimExtractor:
    def __init__(self, resolve: Callable[[DocumentInput], Path]) -> None:
        self._resolve = resolve
        self._coverage: list[CoverageRecord] = []
        self.error: str | None = None

    def extract(self, doc: DocumentInput) -> Iterator[Claim]:
        self.error = None
        try:
            path = self._resolve(doc)
            digest = inspect_document(path).sha256
            if digest.lower() != doc.sha256.lower():
                raise ValueError("document digest mismatch")
            result = extract_pdf_isolated(path)
            if inspect_document(path).sha256 != digest:
                raise ValueError("document changed during extraction")
            claims = []
            for page in result.pages:
                for table_index, table in enumerate(page.tables):
                    confidence = table_confidence(EXTRACTOR, table.cells)
                    if table.inferred:
                        confidence = min(confidence, INFERRED_GRID)
                    for cell in table.cells:
                        key = (
                            f"{doc.id}\0{doc.revision}\0{digest}\0{page.number}\0"
                            f"{table_index}\0{cell.row}\0{cell.column}"
                        )
                        claim_id = sha256(key.encode("utf-8")).hexdigest()
                        claims.append(
                            Claim(
                                id=claim_id,
                                entity_type="pdf_table_cell",
                                entity_key=claim_id,
                                attribute="literal",
                                literal=cell.text,
                                value_text=cell.text if cell.text else None,
                                empty_state=EmptyState.MISSING if not cell.text else None,
                                basis=Basis.UNKNOWN,
                                anchor=Anchor(
                                    doc_id=doc.id,
                                    revision=doc.revision,
                                    location=PdfLocation(page=page.number, bbox=cell.bbox),
                                    extractor=EXTRACTOR,
                                    confidence=confidence,
                                ),
                            )
                        )
        except Exception:
            self.error = "UNREADABLE"
            self._coverage = [
                CoverageRecord(
                    rule_id="extraction", eligible=1, checked=0, unassessed=1, reviewed=0
                )
            ]
            return
        self._coverage = [result.coverage]
        self.error = result.error
        yield from claims

    def coverage(self) -> list[CoverageRecord]:
        return list(self._coverage)
