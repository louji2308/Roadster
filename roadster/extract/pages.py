"""Page-level PDF reading: cache by (file hash, page), read only what is missing, in parallel.

The reader is what makes the unit of work a page rather than a document (PLAN D-47):

1. If every page of the document is already in the page store, nothing is re-read; the document is
   assembled from the artifacts.
2. Otherwise only the missing pages are read, in chunks, each chunk in its own child process with its
   own timeout. A chunk that crashes or times out marks only its own pages UNREADABLE; the other
   chunks still produce claims (per-page failure isolation, ``TODO`` U-1-03).
3. Each page read is written to the store immediately, so an interrupted run resumes where it stopped.

Time (PLAN D-61, P11). Reading a page is the cost of a run: pdfminer interprets its content stream in
pure Python, about 0.7 s for a dense schedule page, and pages do not depend on each other. So:

* A child process first reports the page count, which lets the document be cut into balanced chunks
  instead of being one job. The chunks of every document go through one bounded pool of child
  processes (`prefetch`), so a package of several documents keeps every worker busy and the document
  being turned into claims is never waiting for one that is still being read.
* A page is stored as it was read. The reader stitches a table that runs across pages once, on the
  assembled document, so the chunk size and the worker count can never change what is stitched.
* Pages travel from the child to the store as the dictionaries the child sent: the parent process
  does not rebuild each page as an object and copy it back, which would serialise the workers.

The reader also builds the page map for every page it sees (``roadster.pagemap.map``), so the map and
the extraction never need two passes over the same page.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from math import ceil
from pathlib import Path
from typing import Any

from contracts.models import CoverageRecord

from roadster.extract.isolation import (
    count_pages_isolated,
    page_from_payload,
    read_pages_isolated,
    stored_page,
)
from roadster.extract.pdf import Page, PdfResult, page_to_dict, stitch_cross_page_tables
from roadster.pagemap.map import PageMapEntry, build_page_map
from roadster.pagemap.store import PAGE_ARTIFACT_VERSION, PageStore

EXTRACTOR = "pdfplumber"
PAGE_READER_VERSION = "2"
CHUNK_PAGES = 40
MIN_CHUNK_PAGES = 4
CHUNKS_PER_WORKER = 2
MAX_WORKERS = 8
IO_THREADS = 4
# Decoded pages held between the read and the assembly; more than this are read back from the store.
MEMORY_PAGES = 1500
WORKERS_ENV = "ROADSTER_EXTRACT_WORKERS"

# A reader hands back the pages of one chunk *as read* (not stitched across pages).
ChunkReader = Callable[[Path, list[int] | None], PdfResult]


def default_workers() -> int:
    """Child processes reading at once: the machine's cores up to a cap, or the env override."""
    raw = os.environ.get(WORKERS_ENV)
    if raw:
        try:
            return max(1, int(raw))
        except ValueError:
            pass
    return max(1, min(os.cpu_count() or 1, MAX_WORKERS))


@dataclass
class _Job:
    """One document being read: the planning task, then the chunk tasks it queued."""

    plan: Future[None] | None = None
    chunks: list[Future[list[int]]] = field(default_factory=list)


class PageReader:
    """Reads PDFs page by page through a content-addressed store."""

    def __init__(
        self,
        store: PageStore,
        *,
        reader: ChunkReader | None = None,
        chunk_pages: int = CHUNK_PAGES,
        max_workers: int | None = None,
    ) -> None:
        if chunk_pages < 1:
            raise ValueError("chunk_pages must be positive")
        self.store = store
        # None: the isolated child process, read page by page into the store. A callable replaces it
        # (tests inject failures); it then returns `PdfResult`s and the document is read in one job
        # because its page count cannot be asked for.
        self.reader = reader
        self.chunk_pages = chunk_pages
        self.max_workers = max(1, max_workers if max_workers is not None else default_workers())
        self.page_maps: dict[str, list[PageMapEntry]] = {}
        self.failures: list[dict[str, object]] = []
        self.pages_read_from_pdf = 0
        self.documents_from_store = 0
        self._lock = threading.Lock()
        self._pool: ThreadPoolExecutor | None = None
        self._jobs: dict[str, _Job] = {}
        self._touched: set[str] = set()
        self._failed: dict[str, set[int]] = {}
        # Pages just read are kept here, already decoded, until the document is assembled, so the
        # assembly does not read back from disk what the reader holds. The store is still written.
        self._memory: dict[tuple[str, int], Page] = {}
        self._io: ThreadPoolExecutor | None = None
        self._writes: dict[str, list[tuple[int, Future[Path]]]] = {}

    def __enter__(self) -> PageReader:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Stop the worker threads. A later read starts them again."""
        with self._lock:
            pool, self._pool = self._pool, None
            io, self._io = self._io, None
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
        if io is not None:
            io.shutdown(wait=True)
        with self._lock:
            self._memory.clear()
            self._writes.clear()

    # -- public -------------------------------------------------------------------------------

    def prefetch(self, documents: Iterable[tuple[Path, str]]) -> None:
        """Start reading the missing pages of these (path, file hash) documents; do not wait.

        The largest files are started first, so the longest job is never the last one queued. `read`
        waits for the one document it is asked for.
        """
        unique: dict[str, Path] = {}
        for path, file_sha in documents:
            if file_sha and file_sha not in unique:
                unique[file_sha] = path
        for file_sha, path in sorted(unique.items(), key=lambda item: -_size(item[1])):
            self._start(path, file_sha)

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
        if file_sha not in self.page_maps:
            self.page_maps[file_sha] = build_page_map(file_sha, pages)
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

    # -- jobs ---------------------------------------------------------------------------------

    def _executor(self) -> ThreadPoolExecutor:
        with self._lock:
            if self._pool is None:
                self._pool = ThreadPoolExecutor(
                    max_workers=self.max_workers, thread_name_prefix="page-reader"
                )
            return self._pool

    def _io_executor(self) -> ThreadPoolExecutor:
        """Threads for store reads and writes: they wait on the file system, not on the CPU."""
        with self._lock:
            if self._io is None:
                self._io = ThreadPoolExecutor(max_workers=IO_THREADS, thread_name_prefix="page-store")
            return self._io

    def _start(self, path: Path, file_sha: str) -> _Job:
        with self._lock:
            job = self._jobs.get(file_sha)
            if job is not None:
                return job
            job = _Job()
            self._jobs[file_sha] = job
        job.plan = self._executor().submit(self._plan, path, file_sha, job)
        return job

    def _wait(self, job: _Job) -> None:
        assert job.plan is not None
        job.plan.result()
        # The planning task queued every chunk before it finished, so the list is complete here.
        for chunk in job.chunks:
            chunk.result()

    def _plan(self, path: Path, file_sha: str, job: _Job) -> None:
        """Learn the page count, then queue the chunks that are missing from the store."""
        count = self.store.page_count(file_sha, EXTRACTOR)
        if count is None:
            count = None if self.reader is not None else count_pages_isolated(path)
            if not count:  # unknown (custom reader, unreadable file) or a document with no pages
                self._read_whole(path, file_sha)
                return
            self.store.set_page_count(file_sha, EXTRACTOR, count)
        with self._lock:
            failed = self._failed.get(file_sha, set())
        missing = [
            number
            for number in self.store.missing(
                file_sha, range(1, count + 1), EXTRACTOR, PAGE_ARTIFACT_VERSION
            )
            if number not in failed
        ]
        pool = self._executor()
        for chunk in self._chunks(missing):
            job.chunks.append(pool.submit(self._read_chunk, path, file_sha, chunk))

    def _read_whole(self, path: Path, file_sha: str) -> None:
        """The page count is unknown: read the whole document as one job, which tells it."""
        numbers = self._read_chunk(path, file_sha, None)
        if not numbers:
            with self._lock:
                self.failures.append(
                    {
                        "file_sha": file_sha,
                        "class": "CORRUPT",
                        "reason": "the document could not be read",
                    }
                )
            return
        self.store.set_page_count(file_sha, EXTRACTOR, max(numbers))

    def _pages(self, path: Path, file_sha: str) -> list[Page]:
        with self._lock:
            job = self._jobs.pop(file_sha, None)
        if job is None:
            job = self._start(path, file_sha)
            with self._lock:
                self._jobs.pop(file_sha, None)
        self._wait(job)
        self._flush_writes(file_sha)
        count = self.store.page_count(file_sha, EXTRACTOR)
        if count is None:
            return []
        with self._lock:
            touched = file_sha in self._touched
            failed = set(self._failed.get(file_sha, ()))
        held = {
            number: page
            for number in range(1, count + 1)
            if (page := self._memory.pop((file_sha, number), None)) is not None
        }
        by_number = {
            page.number: page
            for page in self._from_store(
                file_sha, [number for number in range(1, count + 1) if number not in held]
            )
        }
        by_number.update(held)
        for number in failed:
            by_number.setdefault(number, self._unreadable(number))
        if not touched and len(by_number) == count:
            self.documents_from_store += 1
        # Stitched here, once, on the whole document: the stored pages are as read.
        return stitch_cross_page_tables([by_number[number] for number in sorted(by_number)])

    def _from_store(self, file_sha: str, numbers: Iterable[int]) -> list[Page]:
        wanted = list(numbers)

        def load(number: int) -> dict[str, Any] | None:
            return self.store.get(file_sha, number, EXTRACTOR, PAGE_ARTIFACT_VERSION)

        # Artifacts are fetched side by side (each fetch waits on the file system) and turned into
        # pages here in page order, so the result is the same as reading them one at a time.
        artifacts = self._io_executor().map(load, wanted) if len(wanted) > 8 else map(load, wanted)
        return [page_from_payload(artifact["page"]) for artifact in artifacts if artifact is not None]

    def _write_page(self, file_sha: str, number: int, stored: Mapping[str, Any]) -> Path:
        return self.store.put(file_sha, number, EXTRACTOR, PAGE_ARTIFACT_VERSION, stored)

    def _remember(self, file_sha: str, number: int, stored: Mapping[str, Any], page: Page | None) -> None:
        """Queue the artifact write and keep the decoded page for assembly (within a memory bound)."""
        future = self._io_executor().submit(self._write_page, file_sha, number, stored)
        with self._lock:
            self._writes.setdefault(file_sha, []).append((number, future))
            if page is not None and len(self._memory) < MEMORY_PAGES:
                self._memory[(file_sha, number)] = page

    def _flush_writes(self, file_sha: str) -> None:
        """Wait for this document's artifact writes. A page whose write failed is lost, as before."""
        with self._lock:
            writes = self._writes.pop(file_sha, [])
        for number, future in writes:
            try:
                future.result()
            except Exception as exc:
                self._memory.pop((file_sha, number), None)
                self._fail(file_sha, [number], type(exc).__name__)

    # -- chunks -------------------------------------------------------------------------------

    def _chunks(self, numbers: list[int]) -> list[list[int] | None]:
        """Balanced chunks: about two per worker, never smaller than a few pages (each costs a start-up).

        Several chunks per worker keep the pool busy when pages cost different amounts; the size
        floor keeps the fixed cost of a child process small against the pages it reads.
        """
        ordered = sorted(numbers)
        if not ordered:
            return []
        floor = min(MIN_CHUNK_PAGES, self.chunk_pages)
        size = max(floor, min(self.chunk_pages, ceil(len(ordered) / (CHUNKS_PER_WORKER * self.max_workers))))
        return [ordered[index : index + size] for index in range(0, len(ordered), size)]

    def _read_chunk(self, path: Path, file_sha: str, chunk: list[int] | None) -> list[int]:
        """One child process. A failure here loses only this chunk's pages. Returns the pages stored."""
        try:
            if self.reader is None:
                raw_pages, error = read_pages_isolated(path, chunk)
                if error is not None and not raw_pages:
                    return self._fail(file_sha, chunk, error)
                for raw in raw_pages:
                    stored = stored_page(raw)
                    self._remember(file_sha, int(raw["number"]), stored, page_from_payload(stored))
                numbers = [int(raw["number"]) for raw in raw_pages]
            else:
                result = self.reader(path, chunk)
                if result.error is not None and not result.pages:
                    return self._fail(file_sha, chunk, result.error)
                for page in result.pages:
                    self._remember(file_sha, page.number, page_to_dict(page), None)
                numbers = [page.number for page in result.pages]
        except Exception as exc:  # the child already reports UNREADABLE; this is a hard failure
            return self._fail(file_sha, chunk, type(exc).__name__)
        with self._lock:
            self.pages_read_from_pdf += len(numbers)
            self._touched.add(file_sha)
        return numbers

    def _fail(self, file_sha: str, chunk: list[int] | None, reason: str) -> list[int]:
        with self._lock:
            self.failures.append(
                {
                    "file_sha": file_sha,
                    "class": "CORRUPT",
                    "reason": reason,
                    "pages": "all" if chunk is None else f"{chunk[0]}-{chunk[-1]}",
                }
            )
            self._failed.setdefault(file_sha, set()).update(chunk or ())
            self._touched.add(file_sha)
        return []

    @staticmethod
    def _unreadable(number: int) -> Page:
        return Page(number=number, words=(), kind="unreadable", tables=(), characters=())


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def read_document_pages(store: PageStore, path: Path, file_sha: str) -> PdfResult:
    """Convenience wrapper for callers that only need one document read."""
    with PageReader(store) as reader:
        return reader.read(path, file_sha)
