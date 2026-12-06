"""Package ingest, claim extraction and ledger load for one synthetic package."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from contracts.models import Basis, Claim, DocType, Document, Mode, Project

from roadster.extract.isolation import extract_pdf_isolated
from roadster.extract.workbook import WorkbookCell, extract_workbook
from roadster.ingest.inventory import SUPPORTED_FORMATS, inspect_document
from roadster.ledger.claims import Table as LedgerTable
from roadster.ledger.claims import TableCell, TableContext, table_to_claims
from roadster.ledger.repository import Repository
from roadster.pipeline.cache import read_json

INGEST_VERSION = "1"
EXTRACT_VERSION = "2"
LEDGER_VERSION = "1"
TABULAR_FORMATS = frozenset({"pdf", "xlsx"})
_CELL = re.compile(r"^([A-Z]+)([0-9]+)$")


@dataclass(frozen=True)
class PackageDocument:
    id: str
    type: DocType
    revision: str
    path: Path
    relative: str
    format: str
    sha256: str
    status: str


def read_manifest(package: Path) -> dict[str, Any]:
    return read_json(package / "manifest.json")


def project_from(manifest: dict[str, Any]) -> Project:
    raw = manifest["project"]
    limits = raw.get("chainage_limits_m")
    bid_date = _parse_date(raw.get("bid_date"))
    chainage = None
    if isinstance(limits, list) and len(limits) == 2:
        chainage = (Decimal(str(limits[0])), Decimal(str(limits[1])))
    return Project(
        id=str(raw["code"]),
        code=str(raw["code"]),
        mode=Mode(manifest["mode"]),
        bid_date=bid_date,
        chainage_limits_m=chainage,
    )


def _parse_date(value: object) -> date | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _doc_type(value: object) -> DocType:
    try:
        return DocType(str(value))
    except ValueError:
        return DocType.OTHER


def ingest(package: Path, manifest: dict[str, Any]) -> list[PackageDocument]:
    """Hash every listed document and check it against the manifest; never read content."""

    documents: list[PackageDocument] = []
    for entry in manifest["documents"]:
        relative = str(entry["path"])
        path = package / relative
        doc_type = _doc_type(entry["type"])
        if not path.is_file():
            documents.append(
                PackageDocument(
                    id=entry["id"],
                    type=doc_type,
                    revision=entry["revision"],
                    path=path,
                    relative=relative,
                    format="missing",
                    sha256="",
                    status="MISSING",
                )
            )
            continue
        inventory = inspect_document(path, doc_type)
        if inventory.sha256 != entry["sha256"]:
            status = "DIGEST_MISMATCH"
        elif inventory.format not in SUPPORTED_FORMATS:
            status = "UNSUPPORTED"
        else:
            status = "OK"
        documents.append(
            PackageDocument(
                id=entry["id"],
                type=doc_type,
                revision=entry["revision"],
                path=path,
                relative=relative,
                format=inventory.format,
                sha256=inventory.sha256,
                status=status,
            )
        )
    return documents


def describe(document: PackageDocument) -> dict[str, str]:
    return {
        "id": document.id,
        "type": document.type.value,
        "revision": document.revision,
        "path": document.relative,
        "format": document.format,
        "sha256": document.sha256,
        "status": document.status,
    }


def _column_index(letters: str) -> int:
    value = 0
    for letter in letters:
        value = value * 26 + (ord(letter) - ord("A") + 1)
    return value - 1


def _sheet_tables(cells: Iterable[WorkbookCell]) -> list[LedgerTable]:
    by_sheet: dict[str, list[TableCell]] = {}
    for item in cells:
        value = item.cached_value if item.formula is not None else item.value
        if value is None:
            continue
        match = _CELL.match(item.cell)
        if match is None:
            continue
        row = int(match.group(2)) - 1
        column = _column_index(match.group(1))
        by_sheet.setdefault(item.sheet, []).append(
            TableCell(row=row, column=column, text=str(value))
        )
    return [
        LedgerTable(cells=tuple(cells_), index=index, sheet=sheet)
        for index, (sheet, cells_) in enumerate(sorted(by_sheet.items()))
    ]


def _tables(document: PackageDocument) -> tuple[list[LedgerTable], str]:
    if document.format == "pdf":
        result = extract_pdf_isolated(document.path)
        if result.error is not None:
            raise ValueError(result.error)
        tables = [
            LedgerTable(
                cells=tuple(
                    TableCell(row=cell.row, column=cell.column, text=cell.text, bbox=cell.bbox)
                    for cell in table.cells
                ),
                page=page.number,
                index=index,
            )
            for page in result.pages
            for index, table in enumerate(page.tables)
        ]
        return tables, "pdfplumber"
    return _sheet_tables(extract_workbook(document.path)), "openpyxl"


def extract_document(document: PackageDocument) -> tuple[list[Claim], str]:
    """Claims for one document, or an abstention status; a failure never aborts the run."""

    if document.status != "OK":
        return [], document.status
    if document.format not in TABULAR_FORMATS:
        return [], "NOT_TABULAR"
    try:
        tables, extractor = _tables(document)
    except Exception:
        return [], "UNREADABLE"
    context = TableContext(
        doc_id=document.id,
        revision=document.revision,
        extractor=extractor,
        basis=Basis.UNKNOWN,
    )
    claims: list[Claim] = []
    for table in tables:
        claims.extend(table_to_claims(table, context).claims)
    return claims, "OK"


def extract_package(documents: list[PackageDocument]) -> tuple[dict[str, str], list[Claim]]:
    statuses: dict[str, str] = {}
    claims: list[Claim] = []
    for document in documents:
        extracted, status = extract_document(document)
        statuses[document.id] = status
        claims.extend(_engine_claims(extracted, document.type))
    return statuses, sorted(claims, key=lambda claim: claim.id)


def _engine_claims(claims: list[Claim], doc_type: DocType) -> list[Claim]:
    """Map cost workbook fields to engine vocabulary without changing source anchors."""
    if doc_type != DocType.COST_WORKBOOK:
        return claims
    fields = {
        "item_code": "boq_item_code",
        "quantity": "boq_quantity",
        "rate": "boq_rate",
        "amount": "boq_amount",
        "unit": "boq_unit",
        "length_m": "boq_length",
        "width_m": "boq_width",
    }
    return [
        claim.model_copy(update={"attribute": fields.get(claim.attribute, claim.attribute)})
        for claim in claims
    ]


def claims_payload(statuses: dict[str, str], claims: list[Claim]) -> dict[str, Any]:
    return {
        "statuses": dict(sorted(statuses.items())),
        "claims": [claim.model_dump(mode="json") for claim in claims],
    }


def load_claims(payload: dict[str, Any]) -> tuple[dict[str, str], list[Claim]]:
    statuses = {str(key): str(value) for key, value in payload["statuses"].items()}
    return statuses, [Claim.model_validate(item) for item in payload["claims"]]


def write_ledger(
    path: Path, project: Project, documents: list[Document], claims: list[Claim]
) -> None:
    """Rebuild the ledger file from scratch so stale rows from older runs never survive."""

    if path.exists():
        path.unlink()
    with Repository.open(path) as repository:
        repository.add_project(project)
        for document in documents:
            repository.add_document(document)
        repository.add_claims(claims)
