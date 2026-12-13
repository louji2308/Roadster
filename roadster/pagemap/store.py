"""Content-addressed page store (target architecture S4, U-1 and U-2).

One artifact per page, keyed by ``(file_sha, page_index, extractor, extractor_version)``. The
artifact is the page exactly as the extractor saw it: words, characters, tables, features.

Why a store and not the step cache: the step cache reruns the whole extract step when one byte
changes. Keyed by page, a resubmission re-reads only the pages whose bytes changed, and a run that was
interrupted resumes at the page. Keys are content hashes, so the same bytes always produce the same
artifact and the same key, on any machine (PLAN D-47).

Writes are atomic (temporary file, then rename) so a crash mid-write leaves no half artifact. The
store never touches the ledger; only the ingester loads claims (PLAN D-48).
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable, Mapping
from hashlib import sha256
from pathlib import Path
from typing import Any

# 2: a page is stored as read; cross-page table stitching moved to the assembled document (D-61).
# 3: the OCR fields of a page (engine, second read, errors) are kept (P11-08).
# 4: a table read from aligned words, not ruling, is marked inferred (D-63).
PAGE_ARTIFACT_VERSION = "4"
_ARTIFACT = ".json"


class PageStoreError(RuntimeError):
    """A page artifact could not be written or read."""


class PageStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    # -- keys ---------------------------------------------------------------------------------

    def key(self, file_sha: str, page_index: int, extractor: str, version: str) -> str:
        if not file_sha:
            raise PageStoreError("a page artifact needs a file hash")
        if page_index < 1:
            raise PageStoreError("page numbers are 1-based")
        if not extractor or not version:
            raise PageStoreError("a page artifact needs an extractor and a version")
        return f"{file_sha}:{page_index}:{extractor}:{version}"

    def _directory(self, file_sha: str, extractor: str) -> Path:
        return self.root / extractor / file_sha[:2]

    def path_for(self, file_sha: str, page_index: int, extractor: str, version: str) -> Path:
        name = sha256(self.key(file_sha, page_index, extractor, version).encode()).hexdigest()
        return (
            self._directory(file_sha, extractor)
            / f"{file_sha[:12]}-{page_index:05d}-{name[:16]}{_ARTIFACT}"
        )

    # -- reads and writes ---------------------------------------------------------------------

    def has(self, file_sha: str, page_index: int, extractor: str, version: str) -> bool:
        return self.path_for(file_sha, page_index, extractor, version).is_file()

    def get(
        self, file_sha: str, page_index: int, extractor: str, version: str
    ) -> dict[str, Any] | None:
        path = self.path_for(file_sha, page_index, extractor, version)
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(payload, dict) or payload.get("key") != self.key(
            file_sha, page_index, extractor, version
        ):
            return None
        return payload

    def put(
        self,
        file_sha: str,
        page_index: int,
        extractor: str,
        version: str,
        page: Mapping[str, Any],
    ) -> Path:
        path = self.path_for(file_sha, page_index, extractor, version)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "key": self.key(file_sha, page_index, extractor, version),
            "version": version,
            "extractor": extractor,
            "page": dict(page),
        }
        temporary = path.with_suffix(path.suffix + ".tmp")
        try:
            temporary.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
            os.replace(temporary, path)
        except OSError as exc:
            temporary.unlink(missing_ok=True)
            raise PageStoreError(f"page artifact not written: {exc}") from exc
        return path

    def missing(
        self,
        file_sha: str,
        page_numbers: Iterable[int],
        extractor: str,
        version: str,
    ) -> list[int]:
        return [
            number for number in page_numbers if not self.has(file_sha, number, extractor, version)
        ]

    # -- document facts -----------------------------------------------------------------------

    def _facts_path(self, file_sha: str, extractor: str) -> Path:
        return self._directory(file_sha, extractor) / f"{file_sha[:12]}-facts{_ARTIFACT}"

    def page_count(self, file_sha: str, extractor: str) -> int | None:
        path = self._facts_path(file_sha, extractor)
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        value = payload.get("page_count") if isinstance(payload, dict) else None
        if not isinstance(value, int) or value < 0:
            return None
        return value

    def set_page_count(self, file_sha: str, extractor: str, page_count: int) -> None:
        if page_count < 0:
            raise PageStoreError("page count cannot be negative")
        path = self._facts_path(file_sha, extractor)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps({"page_count": page_count}), encoding="utf-8")
        os.replace(temporary, path)

    def stats(self) -> dict[str, int]:
        """Artifact counts, for the run record. Counts only, no content."""
        artifacts = 0
        facts = 0
        if self.root.is_dir():
            for path in self.root.rglob(f"*{_ARTIFACT}"):
                if path.name.endswith(f"-facts{_ARTIFACT}"):
                    facts += 1
                else:
                    artifacts += 1
        return {"artifacts": artifacts, "documents": facts}
