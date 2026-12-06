"""Bounded, in-memory content cache and optional independent PDF read hook."""

from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path

from roadster.extract.isolation import extract_pdf_isolated
from roadster.extract.pdf import PdfResult
from roadster.ingest.inventory import inspect_document

PdfReader = Callable[[Path], PdfResult]


class PdfReadCache:
    def __init__(
        self,
        reader: PdfReader = extract_pdf_isolated,
        second_reader: PdfReader | None = None,
        max_entries: int = 16,
    ) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be positive")
        self.reader = reader
        self.second_reader = second_reader
        self.max_entries = max_entries
        self._entries: OrderedDict[str, PdfResult] = OrderedDict()

    def read(self, path: Path) -> PdfResult:
        digest = inspect_document(path).sha256
        if digest in self._entries:
            self._entries.move_to_end(digest)
            return self._entries[digest]
        result = self.reader(path)
        if result.error is None and inspect_document(path).sha256 == digest:
            self._entries[digest] = result
            if len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)
        return result

    def read_with_second(self, path: Path) -> tuple[PdfResult, PdfResult | None]:
        primary = self.read(path)
        alternative = self.second_reader(path) if self.second_reader else None
        return primary, alternative
