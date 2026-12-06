"""Content-addressed input inventory without logging document content."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

SUPPORTED_FORMATS = frozenset({"pdf", "xlsx", "kmz", "pptx"})


@dataclass(frozen=True)
class DocumentInventory:
    sha256: str
    format: str


def inspect_document(path: Path) -> DocumentInventory:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    suffix = path.suffix.lower().removeprefix(".")
    return DocumentInventory(
        sha256=digest.hexdigest(),
        format=suffix if suffix in SUPPORTED_FORMATS else "unsupported",
    )
