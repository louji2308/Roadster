"""Content-addressed input inventory without logging document content."""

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


def inspect_document(path: Path, doc_type: DocType = DocType.OTHER) -> DocumentInventory:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    suffix = path.suffix.lower().removeprefix(".")
    return DocumentInventory(
        sha256=digest.hexdigest(),
        format=suffix if suffix in SUPPORTED_FORMATS else "unsupported",
        doc_type=doc_type,
    )
