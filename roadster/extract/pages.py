"""Page-level PDF reading: cache by (file hash, page), read only what is missing.

The reader is what makes the unit of work a page rather than a document (PLAN D-47):

1. If every page of the document is already in the page store, nothing is re-read; the document is
   assembled from the artifacts.
2. Otherwise only the missing pages are read, in chunks, each chunk in its own child process with its
   own timeout. A chunk that crashes or times out marks only its own pages UNREADABLE; the other
   chunks still produce claims (per-page failure isolation, ``TODO`` U-1-03).
3. Each page read is written to the store immediately, so an interrupted run resumes where it stopped.

The reader also builds the page map for every page it sees (``roadster.pagemap.map``), so the map and
the extraction never need two passes over the same page.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from typing import Any

from contracts.models import CoverageRecord

from roadster.extract.isolation import extract_pdf_isolated, page_from_payload
from roadster.extract.pdf import Page, PdfResult
from roadster.pagemap.map import PageMapEntry, build_page_map
from roadster.pagemap.store import PAGE_ARTIFACT_VERSION, PageStore

EXTRACTOR = "pdfplumber"
PAGE_READER_VERSION = "1"
CHUNK_PAGES = 40
MAX_WORKERS = 4

ChunkReader = Callable[[Path, list[int] | None], PdfResult]


class PageReader:
    """Reads PDFs page by page through a content-addressed store."""

    def __init__(
        self,
        store: PageStore,
        *,
        reader: ChunkReader = extract_pdf_isolated,
        chunk_pages: int = CHUNK_PAGES,
        max_workers: int = MAX_WORKERS,
    ) -> None:
        if chunk_pages < 1:
            raise ValueError("chunk_pages must be positive")
        self.store = store
        self.reader = reader
        self.chunk_pages = chunk_pages
        self.max_workers = max(1, max_workers)
        self.page_maps: dict[str, list[PageMapEntry]] = {}
        self.failures: list[dict[str, object]] = []
        self.pages_read_from_pdf = 0
        self.documents_from_store = 0

    # -- public -------------------------------------------------------------------------------

    def read(self, path: Path, file_sha: str) -> PdfResult:
        """The document as a ``PdfResult``, from the store plus whatever had to be read."""
        pages = self._pages(path, file_sha)
        if not pages:
            return PdfResult(
                pages=(),
                coverage=CoverageRecord(
                    rule_id="extraction", eligible=1, checked=0, unassessed=1, reviewed=0
                ),
                error="UNREADABLE",
            )
        self.page_maps.setdefault(file_sha, [entry for entry in build_page_map(file_sha, pages)])
        unreadable = [page.number for page in pages if page.kind != "text"]
        return PdfResult(
            pages=tuple(pages),
            coverage=CoverageRecord(
                rule_id="extraction",
                eligible=len(pages),
                checked=len(pages) - len(unreadable),
                unassessed=len(unreadable),
                reviewed=0,
                unreadable_pages=unreadable,
            ),
        )

    def page_map_payload(self) -> dict[str, Any]:
        """The page map artifact: one record per page, plus document-level failures."""
        pages = [entry.as_payload() for entries in self.page_maps.values() for entry in entries]
        by_class: dict[str, int] = {}
        by_cost: dict[str, int] = {}
        for entry in pages:
            name = str(entry["class"])
            by_class[name] = by_class.get(name, 0) + 1
            by_cost[str(entry["cost_estimate"])] = by_cost.get(str(entry["cost_estimate"]), 0) + 1
        return {
            "version": PAGE_READER_VERSION,
            "summary": {
                "pages": len(pages),
                "classes": dict(sorted(by_class.items())),
                "cost": dict(sorted(by_cost.items())),
                "read_from_pdf": self.pages_read_from_pdf,
                "documents_from_store": self.documents_from_store,
            },
            "documents": self.failures,
            "pages": pages,
        }

    # -- internals ----------------------------------------------------------------------------

    def _known_count(self, file_sha: str) -> int | None:
        return self.store.page_count(file_sha, EXTRACTOR)

    def _from_store(self, file_sha: str, numbers: Iterable[int]) -> list[Page]:
        pages: list[Page] = []
        for number in numbers:
            artifact = self.store.get(file_sha, number, EXTRACTOR, PAGE_ARTIFACT_VERSION)
            if artifact is None:
                continue
            pages.append(page_from_payload(artifact["page"]))
        return pages

    def _pages(self, path: Path, file_sha: str) -> list[Page]:
        count = self._known_count(file_sha)
        if count is not None:
            cached = self._from_store(file_sha, range(1, count + 1))
            if len(cached) == count:
                self.documents_from_store += 1
                return cached
            missing = self.store.missing(
                file_sha, range(1, count + 1), EXTRACTOR, PAGE_ARTIFACT_VERSION
            )
            fresh = self._read_chunks(path, file_sha, missing)
            by_number = {page.number: page for page in cached}
            by_number.update({page.number: page for page in fresh})
            return [by_number[number] for number in sorted(by_number)]

        # First sight of these bytes: read the document, which also tells us its page count.
        fresh = self._read_chunks(path, file_sha, None)
        if not fresh:
            self.failures.append(
                {
                    "file_sha": file_sha,
                    "class": "CORRUPT",
                    "reason": "the document could not be read",
                }
            )
            return []
        self.store.set_page_count(file_sha, EXTRACTOR, max(page.number for page in fresh))
        return sorted(fresh, key=lambda page: page.number)

    def _read_chunks(self, path: Path, file_sha: str, numbers: list[int] | None) -> list[Page]:
        chunks = self._chunks(numbers)
        if not chunks:
            return []
        if len(chunks) == 1:
            return self._read_chunk(path, file_sha, chunks[0])
        workers = min(self.max_workers, len(chunks))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(lambda chunk: self._read_chunk(path, file_sha, chunk), chunks))
        return [page for pages in results for page in pages]

    def _chunks(self, numbers: list[int] | None) -> list[list[int] | None]:
        if numbers is None:
            return [None]
        ordered = sorted(numbers)
        return [
            ordered[index : index + self.chunk_pages]
            for index in range(0, len(ordered), self.chunk_pages)
        ]

    def _read_chunk(self, path: Path, file_sha: str, chunk: list[int] | None) -> list[Page]:
        """One child process. A failure here loses only this chunk's pages."""
        try:
            result = self.reader(path, chunk)
        except Exception as exc:  # the child already reports UNREADABLE; this is a hard failure
            self._record_failure(file_sha, chunk, type(exc).__name__)
            return [self._unreadable(number) for number in chunk or []]
        if result.error is not None and not result.pages:
            self._record_failure(file_sha, chunk, result.error)
            return [self._unreadable(number) for number in chunk or []]
        for page in result.pages:
            self._write(file_sha, page)
        self.pages_read_from_pdf += len(result.pages)
        return list(result.pages)

    def _write(self, file_sha: str, page: Page) -> None:
        self.store.put(file_sha, page.number, EXTRACTOR, PAGE_ARTIFACT_VERSION, asdict(page))

    def _record_failure(self, file_sha: str, chunk: list[int] | None, reason: str) -> None:
        self.failures.append(
            {
                "file_sha": file_sha,
                "class": "CORRUPT",
                "reason": reason,
                "pages": "all" if chunk is None else f"{chunk[0]}-{chunk[-1]}",
            }
        )

    @staticmethod
    def _unreadable(number: int) -> Page:
        return Page(number=number, words=(), kind="unreadable", tables=(), characters=())


def read_document_pages(store: PageStore, path: Path, file_sha: str) -> PdfResult:
    """Convenience wrapper for callers that only need one document read."""
    return PageReader(store).read(path, file_sha)
