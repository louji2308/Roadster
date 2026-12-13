"""Content-addressed input inventory without logging document content."""

import os
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from contracts.models import DocType

SUPPORTED_FORMATS = frozenset({"pdf", "xlsx", "xls", "csv", "ods", "docx", "kmz", "pptx"})


@dataclass(frozen=True)
class DocumentInventory:
    sha256: str
    format: str
    doc_type: DocType


_BUFFER = 4 * 1024 * 1024


def file_sha256(path: Path) -> str:
    """SHA-256 of a file's bytes, read once into one reused buffer."""
    digest = sha256()
    buffer = bytearray(_BUFFER)
    view = memoryview(buffer)
    with path.open("rb", buffering=0) as stream:
        while count := stream.readinto(buffer):
            digest.update(view[:count])
    return digest.hexdigest()


def file_sha256_many(paths: Iterable[Path]) -> list[str]:
    """`file_sha256` of each path, in order, with the files read concurrently.

    Hashing releases the interpreter lock, so files hash side by side up to the core count. The
    digests are the same as hashing one file at a time.
    """
    items = list(paths)
    if len(items) < 2:
        return [file_sha256(path) for path in items]
    workers = max(1, min(len(items), os.cpu_count() or 1, 8))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(file_sha256, items))


def inspect_document(path: Path, doc_type: DocType = DocType.OTHER) -> DocumentInventory:
    digest = file_sha256(path)
    suffix = path.suffix.lower().removeprefix(".")
    return DocumentInventory(
        sha256=digest,
        format=suffix if suffix in SUPPORTED_FORMATS else "unsupported",
        doc_type=doc_type,
    )
