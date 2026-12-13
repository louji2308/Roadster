"""Package ingest, claim extraction and ledger load for one staged package."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

from contracts.models import (
    Anchor,
    Basis,
    Claim,
    DocType,
    Document,
    EmptyState,
    Mode,
    PdfLocation,
    Project,
    UnmappedHeader,
)

from roadster.engines.derivation.claims import claims_from_pages as derivation_claims
from roadster.engines.geospatial.claims import alignment_claims
from roadster.engines.identity.claims import (
    claims_from_kmz_names,
    claims_from_pdf_pages,
    claims_from_slides,
    claims_from_workbook,
    length_claim,
)
from roadster.engines.interval.claims import claims_from_table as interval_claims
from roadster.engines.kmz.claims import claims_from_placemarks, claims_from_structure_table
from roadster.engines.workbook.claims import claims_from_workbook as workbook_cell_claims
from roadster.extract.isolation import extract_pdf_isolated
from roadster.extract.kmz import extract_map
from roadster.extract.pages import PageReader
from roadster.extract.prose import claims_from_prose
from roadster.extract.references import reference_claims
from roadster.extract.slides import extract_slide_text
from roadster.extract.workbook import WorkbookCell, extract_workbook
from roadster.ingest.inventory import SUPPORTED_FORMATS, file_sha256_many
from roadster.ledger.claims import Table as LedgerTable
from roadster.ledger.claims import TableCell, TableContext, table_to_claims
from roadster.ledger.confidence import EXACT_TEXT, INFERRED_GRID, table_confidence
from roadster.ledger.keys import document_local_key
from roadster.ledger.numbers import read_decimal
from roadster.ledger.repository import Repository
from roadster.match.patterns import pattern
from roadster.pipeline.cache import read_json

INGEST_VERSION = "1"
EXTRACT_VERSION = "13"
LEDGER_VERSION = "1"
TABULAR_FORMATS = frozenset({"pdf", "docx", "xlsx", "xls", "csv", "ods"})
STRUCTURED_FORMATS = frozenset({"kmz", "pptx"})
_CELL = re.compile(r"^([A-Z]+)([0-9]+)$")
CHECKED_PAGE_KIND = "text"
INCONCLUSIVE_REASON = "INCONCLUSIVE: schedule-like table matched no structure pattern"
_COST_LABEL_ATTRIBUTES = {
    "cost_in_figures_label": "cost_in_figures",
    "cost_in_words_label": "cost_in_words",
}
_EXTRA_LABEL_ATTRIBUTES = {
    "chainage_limits_label": "chainage_limits",
    "structure_count_label": "structure_count",
}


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
    entries = list(manifest["documents"])
    present = [package / str(entry["path"]) for entry in entries if (package / str(entry["path"])).is_file()]
    # Every file is hashed in one concurrent pass; the checks below then run in manifest order.
    digests = dict(zip(present, file_sha256_many(present), strict=True))
    for entry in entries:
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
        digest = digests[path]
        suffix = path.suffix.lower().removeprefix(".")
        document_format = suffix if suffix in SUPPORTED_FORMATS else "unsupported"
        if digest != entry["sha256"]:
            status = "DIGEST_MISMATCH"
        elif document_format not in SUPPORTED_FORMATS:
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
                format=document_format,
                sha256=digest,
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


@dataclass(frozen=True)
class ReadUnit:
    """One page of a PDF or one sheet of a workbook, as the extractor saw it."""

    kind: str
    ref: int | str
    read: bool
    reason: str | None


def _tables(document: PackageDocument) -> tuple[list[LedgerTable], str]:
    tables, extractor, _, _ = _read_tables(document)
    return tables, extractor


HEADER_TOP_ROWS = 2


def expand_header_spans(cells: Iterable[Any]) -> list[TableCell]:
    """Table cells with a merged header cell's text carried into every column and row it spans (P10-04).

    Only the two top rows of a table are expanded: a merged header names every column it covers, but
    a merged data cell is left as read, so one value is never counted twice.
    """

    cells = list(cells)
    if not cells:
        return []
    top = min(cell.row for cell in cells)
    out: dict[tuple[int, int], TableCell] = {}
    for cell in cells:
        out.setdefault(
            (cell.row, cell.column),
            TableCell(row=cell.row, column=cell.column, text=cell.text, bbox=cell.bbox),
        )
    unit_rows = {
        row for row in {cell.row for cell in cells if cell.row - top == 1}
        if all(
            not cell.text.strip() or _is_unit_text(cell.text)
            for cell in cells if cell.row == row
        )
    }
    for cell in cells:
        if cell.row - top >= HEADER_TOP_ROWS or not cell.text.strip():
            continue
        for row in range(cell.row, cell.row + max(1, cell.row_span)):
            if row - top >= HEADER_TOP_ROWS or (row - top == 1 and row not in unit_rows):
                continue
            for column in range(cell.column, cell.column + max(1, cell.column_span)):
                if (row, column) in out and out[(row, column)].text.strip():
                    continue
                out[(row, column)] = TableCell(row=row, column=column, text=cell.text, bbox=cell.bbox)
    return [out[key] for key in sorted(out)]


def _is_unit_text(text: str) -> bool:
    from roadster.ledger.claims import _is_unit

    return _is_unit(text.strip())


def _read_pdf(document: PackageDocument, reader: PageReader | None):
    """One document read. With a reader, pages already in the page store are never re-read."""
    if document.path.suffix.lower() == ".docx":
        from roadster.extract.docx import extract_docx
        return extract_docx(document.path)
    if reader is not None and document.sha256:
        return reader.read(document.path, document.sha256)
    return extract_pdf_isolated(document.path)


def _page_reason(page: Any) -> str | None:
    """Why a page is not a clean read; a missing second OCR read is recorded on a page that was read."""
    if page.kind != CHECKED_PAGE_KIND:
        return page.kind if not page.ocr_errors else page.kind + ": " + "; ".join(page.ocr_errors)
    if page.ocr and not page.second_words and page.ocr_errors:
        return "single OCR read: " + "; ".join(page.ocr_errors)
    return None


def _read_tables(
    document: PackageDocument, reader: PageReader | None = None, result: Any = None
) -> tuple[list[LedgerTable], str, list[ReadUnit], tuple[WorkbookCell, ...]]:
    """Tables of one document. `result` is the document's PDF read when the caller already has it."""
    if document.format == "docx":
        result = result if result is not None else _read_pdf(document, reader)
        if result.error is not None:
            raise ValueError(result.error)
        units = [ReadUnit(kind="page", ref=page.number, read=True, reason=None) for page in result.pages]
        return [], "docx-text", units, ()
    if document.format == "pdf":
        result = result if result is not None else _read_pdf(document, reader)
        if result.error is not None:
            raise ValueError(result.error)
        units = [
            ReadUnit(
                kind="page",
                ref=page.number,
                read=page.kind == CHECKED_PAGE_KIND,
                reason=_page_reason(page),
            )
            for page in result.pages
        ]
        tables = [
            LedgerTable(
                cells=tuple(expand_header_spans(table.cells)),
                page=page.number,
                index=index,
                inferred=table.inferred,
            )
            for page in result.pages
            for index, table in enumerate(page.tables)
        ]
        return tables, "pdfplumber", units, ()
    if document.format == "csv":
        from roadster.extract.workbook import extract_csv
        cells = extract_csv(document.path)
    elif document.format == "xls":
        from roadster.extract.workbook import extract_xls
        cells = extract_xls(document.path)
    elif document.format == "ods":
        from roadster.extract.workbook import extract_ods
        cells = extract_ods(document.path)
    else:
        cells = extract_workbook(document.path)
    sheets = sorted({item.sheet for item in cells})
    units = [ReadUnit(kind="sheet", ref=sheet, read=True, reason=None) for sheet in sheets]
    return _sheet_tables(cells), "openpyxl", units, cells


def _read_placemarks_or_slides(
    document: PackageDocument,
) -> tuple[list[Claim], str, list[dict[str, Any]]]:
    """Claims from a KMZ's placemarks or a PPTX's slide text; a failure abstains the document."""
    try:
        if document.format == "kmz":
            placemarks, alignments = extract_map(document.path)
            claims = claims_from_placemarks(document.id, document.revision, placemarks)
            claims.extend(alignment_claims(document.id, document.revision, alignments))
            claims.extend(
                claims_from_kmz_names(
                    document.id,
                    document.revision,
                    document.type.value,
                    [document.relative, *(placemark.name for placemark in placemarks)],
                )
            )
            units = [ReadUnit(kind="placemarks", ref="doc.kml", read=True, reason=None)]
        else:
            slides: list[dict[str, Any]] = [
                {"slide": number, "text": text}
                for number, text in extract_slide_text(document.path)
            ]
            claims = claims_from_slides(document.id, document.revision, document.type.value, slides)
            units = [
                ReadUnit(kind="slide", ref=item["slide"], read=True, reason=None) for item in slides
            ]
    except Exception:
        return [], "UNREADABLE", [_document_record(document, "UNREADABLE", 0)]
    return claims, "OK", _unit_records(document, units, claims)


def extract_document(
    document: PackageDocument,
    unmapped: list[UnmappedHeader] | None = None,
    *,
    reader: PageReader | None = None,
) -> tuple[list[Claim], str, list[dict[str, Any]]]:
    """Claims, status and extraction records for one document; a failure never aborts the run.

    Headers that stayed unmapped are appended to `unmapped` when a list is given.
    """

    if document.status != "OK":
        return [], document.status, [_document_record(document, document.status, 0)]
    if document.format in STRUCTURED_FORMATS:
        return _read_placemarks_or_slides(document)
    if document.format not in TABULAR_FORMATS:
        return [], "NOT_TABULAR", [_document_record(document, "NOT_TABULAR", 0)]
    try:
        # A PDF or DOCX is read once; the tables and the engine claims both work from that read.
        result = _read_pdf(document, reader) if document.format in ("pdf", "docx") else None
        tables, extractor, units, cells = _read_tables(document, reader, result)
    except Exception:
        return [], "UNREADABLE", [_document_record(document, "UNREADABLE", 0)]
    identity = claims_from_workbook(document.id, document.revision, document.type.value, cells)
    context = TableContext(
        doc_id=document.id,
        revision=document.revision,
        extractor=extractor,
        basis=Basis.UNKNOWN,
        confidence=table_confidence(extractor, [cell for table in tables for cell in table.cells]),
    )
    claims: list[Claim] = []
    for table in tables:
        batch = table_to_claims(
            table,
            replace(context, confidence=min(context.confidence, INFERRED_GRID))
            if table.inferred
            else context,
        )
        claims.extend(batch.claims)
        if unmapped is not None:
            unmapped.extend(batch.unmapped)
    inconclusive: set[int] = set()
    if document.format in ("pdf", "docx"):
        try:
            engine_claims, inconclusive = _pdf_engine_claims(document, reader, result)
        except Exception:
            return claims, "UNREADABLE", [_document_record(document, "UNREADABLE", len(claims))]
        claims.extend(engine_claims)
    claims.extend(workbook_cell_claims(document.id, document.revision, cells))
    claims.extend(identity)
    lengths = [
        length_claim(claim, document.type.value, claim.value_decimal)
        for claim in claims
        if claim.attribute == "project_length_km" and claim.value_decimal is not None
    ]
    claims.extend(lengths)
    return claims, "OK", _unit_records(document, _mark_inconclusive(units, inconclusive), claims)


def _document_record(document: PackageDocument, reason: str, count: int) -> dict[str, Any]:
    return {
        "doc_id": document.id,
        "unit": "document",
        "ref": None,
        "status": "abstained",
        "claims": count,
        "reason": reason,
    }


def _unit_records(
    document: PackageDocument, units: list[ReadUnit], claims: list[Claim]
) -> list[dict[str, Any]]:
    counts: dict[tuple[str, int | str], int] = {}
    for claim in claims:
        location = claim.anchor.location
        ref: int | str = location.page if isinstance(location, PdfLocation) else location.sheet
        key = ("page" if isinstance(location, PdfLocation) else "sheet", ref)
        counts[key] = counts.get(key, 0) + 1
    return [
        {
            "doc_id": document.id,
            "unit": unit.kind,
            "ref": unit.ref,
            "status": "read" if unit.read else "abstained",
            "claims": counts.get((unit.kind, unit.ref), 0),
            "reason": unit.reason,
        }
        for unit in units
    ]


def _mark_inconclusive(units: list[ReadUnit], pages: set[int]) -> list[ReadUnit]:
    """A read page holding a schedule-like table that matched no pattern is reported as INCONCLUSIVE."""

    return [
        ReadUnit(kind=unit.kind, ref=unit.ref, read=False, reason=INCONCLUSIVE_REASON)
        if unit.kind == "page" and unit.read and unit.ref in pages
        else unit
        for unit in units
    ]


def _label_attribute(text: str, attributes: dict[str, str]) -> str | None:
    for pattern_id, attribute in attributes.items():
        if pattern(pattern_id).test(text) is not None:
            return attribute
    return None


def _is_schedule_like(cells: Iterable[Any]) -> bool:
    """True when the header row names a chainage or a count, so the table claims to be a schedule."""

    cells = list(cells)
    if not cells:
        return False
    header_row = min(cell.row for cell in cells)
    return any(
        pattern("schedule_chainage_header").test(cell.text.strip()) is not None
        or pattern("schedule_count_header").test(cell.text.strip()) is not None
        for cell in cells
        if cell.row == header_row
    )


def _alias(claim: Claim, attribute: str, **changes: Any) -> Claim:
    """Create a distinct engine vocabulary view of an extracted source token."""
    identifier = sha256(f"{claim.id}\0{attribute}".encode()).hexdigest()
    return claim.model_copy(update={"id": identifier, "attribute": attribute, **changes})


def _as_read(claim: Claim, engine: str) -> Claim:
    """A claim from one OCR read: its id and extractor carry the engine, so two reads never collide."""
    return claim.model_copy(
        update={
            "id": f"{engine}:{claim.id}",
            "anchor": claim.anchor.model_copy(update={"extractor": engine}),
        }
    )


def _ocr_read_claims(document: PackageDocument, page: Any) -> list[Claim]:
    """Claims from each OCR read of one scanned page; the skeptic counts the reads (D-52)."""
    from roadster.extract.ocr import PRIMARY_ENGINE, SECOND_ENGINE

    primary = page.ocr_engine or PRIMARY_ENGINE
    second = SECOND_ENGINE if primary == PRIMARY_ENGINE else PRIMARY_ENGINE
    reads = [(primary, page.words)]
    if page.second_words:
        reads.append((second, page.second_words))
    out: list[Claim] = []
    for engine, words in reads:
        read = replace(page, words=words, characters=words, tables=(), ocr=False)
        found = [
            *claims_from_pdf_pages(document.id, document.revision, document.type.value, [read]),
            *derivation_claims(document.id, document.revision, [read]),
            *reference_claims(document.id, document.revision, [read]),
            *claims_from_prose(document.id, document.revision, [read]),
        ]
        out.extend(_as_read(claim, engine) for claim in found)
    return out


def _pdf_engine_claims(
    document: PackageDocument, reader: PageReader | None = None, result: Any = None
) -> tuple[list[Claim], set[int]]:
    """Engine claims for one PDF, and the pages holding an unmatched schedule-like table."""

    result = result if result is not None else _read_pdf(document, reader)
    if result.error is not None:
        raise ValueError(result.error)
    design_chainages = any(
        pattern("design_chainage_phrase").test(
            " ".join(word.text for word in page.words).casefold()
        )
        is not None
        for page in result.pages
    )
    inconclusive: set[int] = set()
    plain = [page for page in result.pages if not page.ocr]
    claims = claims_from_pdf_pages(
        document.id, document.revision, document.type.value, plain
    )
    derived = derivation_claims(document.id, document.revision, plain)
    claims.extend(derived)
    claims.extend(reference_claims(document.id, document.revision, plain))
    claims.extend(
        _alias(c, "project_length_km", entity_type="PROJECT", entity_key="PROJECT")
        for c in derived
        if c.entity_type == "stated_length"
    )
    claims.extend(claims_from_prose(document.id, document.revision, plain))
    for page in result.pages:
        if page.ocr:
            claims.extend(_ocr_read_claims(document, page))
    for page in result.pages:
        for table_index, table in enumerate(page.tables):
            claims.extend(_cost_claims(document, page.number, table_index, table.cells))
            if design_chainages:
                ledger_table = LedgerTable(
                    cells=tuple(
                        TableCell(row=c.row, column=c.column, text=c.text, bbox=c.bbox)
                        for c in table.cells
                    ),
                    page=page.number,
                    index=page.tables.index(table),
                )
                context = TableContext(
                    doc_id=document.id,
                    revision=document.revision,
                    extractor="pdfplumber",
                    basis=Basis.DESIGN,
                )
                claims.extend(
                    _alias(c, "chainage", basis=Basis.DESIGN)
                    for c in table_to_claims(ledger_table, context).claims
                    if c.attribute == "chainage" and c.chainage_m is not None
                )
            rows_for_extra: dict[int, dict[int, Any]] = {}
            for cell in table.cells:
                rows_for_extra.setdefault(cell.row, {})[cell.column] = cell
            for row in rows_for_extra.values():
                for column, cell in row.items():
                    attribute = _label_attribute(cell.text.strip(), _EXTRA_LABEL_ATTRIBUTES)
                    value = row.get(column + 1)
                    if value and attribute is not None:
                        number = (
                            read_decimal(value.text) if attribute == "structure_count" else None
                        )
                        if attribute == "chainage_limits" or isinstance(number, Decimal):
                            claims.append(
                                _extra_cell_claim(
                                    document,
                                    page.number,
                                    value,
                                    attribute,
                                    number if isinstance(number, Decimal) else None,
                                )
                            )
                        elif value.text.strip():
                            claims.append(
                                _extra_cell_claim(
                                    document,
                                    page.number,
                                    value,
                                    attribute,
                                    None,
                                    empty_state=EmptyState.UNREADABLE,
                                    reason=(
                                        f"{attribute.replace('_', ' ')} {value.text.strip()!r} "
                                        "is not a readable number"
                                    ),
                                )
                            )
                    if pattern("edition_citation_irc").test(cell.text.strip()) is not None:
                        claims.append(
                            _extra_cell_claim(document, page.number, cell, "edition_citation", None)
                        )
            if document.type == DocType.TCS_SCHEDULE:
                intervals = interval_claims(document.id, document.revision, page.number, table)
                claims.extend(intervals)
                claims.extend(
                    _alias(c, "tcs_from" if c.attribute == "chainage_from" else "tcs_to")
                    for c in intervals
                    if c.attribute in {"chainage_from", "chainage_to"}
                )
            if document.type in {DocType.SCHEDULE_B, DocType.REPORT}:
                structures = claims_from_structure_table(
                    document.id, document.revision, page.number, table
                )
                if not structures and _is_schedule_like(table.cells):
                    inconclusive.add(page.number)
                claims.extend(_alias(c, "chainage", entity_type="STRUCTURE") for c in structures)
                rows: dict[int, dict[int, Any]] = {}
                for cell in table.cells:
                    rows.setdefault(cell.row, {})[cell.column] = cell
                if not rows:
                    continue
                headers = rows[min(rows)]
                columns: dict[int, str] = {}
                for column, cell in headers.items():
                    label = cell.text.lower().strip()
                    if pattern("span_arrangement_header").test(label) is not None:
                        columns[column] = "span_arrangement"
                    elif pattern("carriageway_width_header").test(label) is not None:
                        columns[column] = "carriageway_width"
                by_code = {c.entity_key: c for c in structures}
                for row in rows.values():
                    for cell in row.values():
                        match = pattern("structure_code_prefix").test(cell.text)
                        if not match or match.group(1) not in by_code:
                            continue
                        source = by_code[match.group(1)]
                        for column, attribute in columns.items():
                            value = row.get(column)
                            if value is None or not value.text.strip():
                                continue
                            number = (
                                read_decimal(value.text)
                                if attribute == "carriageway_width"
                                else None
                            )
                            numeric = number if isinstance(number, Decimal) else None
                            anchor = source.anchor.model_copy(
                                update={"location": PdfLocation(page=page.number, bbox=value.bbox)}
                            )
                            claims.append(
                                _alias(
                                    source,
                                    attribute,
                                    entity_type="STRUCTURE",
                                    literal=value.text,
                                    value_decimal=numeric,
                                    value_text=None if numeric is not None else value.text,
                                    chainage_m=None,
                                    anchor=anchor,
                                )
                            )
                        break
    return claims, inconclusive


def _extra_cell_claim(
    document: PackageDocument,
    page: int,
    cell: Any,
    attribute: str,
    number: Decimal | None,
    *,
    entity_type: str = "document",
    entity_key: str | None = None,
    unit: str | None = None,
    empty_state: EmptyState | None = None,
    reason: str | None = None,
) -> Claim:
    identifier = sha256(
        f"{document.id}\0{document.revision}\0{page}\0{cell.bbox}\0{attribute}".encode()
    ).hexdigest()
    return Claim(
        id=identifier,
        entity_type=entity_type,
        entity_key=entity_key or document_local_key(document.id, f"p{page}", str(cell.bbox)),
        attribute=attribute,
        literal=cell.text,
        value_text=cell.text if number is None else None,
        value_decimal=number,
        unit=unit,
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id=document.id,
            revision=document.revision,
            location=PdfLocation(page=page, bbox=cell.bbox),
            extractor="pdfplumber",
            confidence=EXACT_TEXT,
        ),
        empty_state=empty_state,
        reason=reason,
    )


def _cost_claims(
    document: PackageDocument, page: int, table_index: int, cells: Iterable[Any]
) -> list[Claim]:
    """Amount in figures and in words from label/value rows of one table.

    Both claims share the table's entity key so the numerals-versus-words rule can pair them.
    Two amounts of the same kind in one table would make that pairing a guess, so both are kept
    as UNREADABLE claims with their literal text and no value, never paired and never dropped.
    """

    rows: dict[int, dict[int, Any]] = {}
    for cell in cells:
        rows.setdefault(cell.row, {})[cell.column] = cell
    claims: list[Claim] = []
    for row in rows.values():
        for column, cell in row.items():
            attribute = _label_attribute(cell.text.strip(), _COST_LABEL_ATTRIBUTES)
            value = row.get(column + 1)
            if attribute is None or value is None or not value.text.strip():
                continue
            number = read_decimal(value.text) if attribute == "cost_in_figures" else None
            claims.append(
                _extra_cell_claim(
                    document,
                    page,
                    value,
                    attribute,
                    number if isinstance(number, Decimal) else None,
                    entity_type="COST",
                    entity_key=document_local_key(document.id, f"p{page}", f"t{table_index}"),
                    unit="INR" if attribute == "cost_in_figures" else None,
                )
            )
    if len({claim.attribute for claim in claims}) != len(claims):
        return [
            claim.model_copy(
                update={
                    "value_decimal": None,
                    "value_text": None,
                    "unit": None,
                    "empty_state": EmptyState.UNREADABLE,
                    "reason": (
                        "two amounts of the same kind in one table; neither can be paired "
                        "with its counterpart"
                    ),
                }
            )
            for claim in claims
        ]
    return claims


def extract_package(
    documents: list[PackageDocument],
    unmapped: list[UnmappedHeader] | None = None,
    *,
    reader: PageReader | None = None,
) -> tuple[dict[str, str], list[Claim], list[dict[str, Any]]]:
    statuses: dict[str, str] = {}
    claims: list[Claim] = []
    records: list[dict[str, Any]] = []
    if reader is not None:
        # Every PDF's missing pages are read by one shared pool while the documents are turned into
        # claims one after another, so the claims of one document are built as the next is read.
        reader.prefetch(
            (document.path, document.sha256)
            for document in documents
            if document.status == "OK" and document.format == "pdf" and document.sha256
        )
    try:
        for document in documents:
            extracted, status, document_records = extract_document(
                document, unmapped, reader=reader
            )
            statuses[document.id] = status
            records.extend(document_records)
            claims.extend(_engine_claims(extracted, document.type))
    finally:
        if reader is not None:
            reader.close()
    return statuses, sorted(claims, key=lambda claim: claim.id), records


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


def unmapped_rows(items: Iterable[UnmappedHeader]) -> list[dict[str, Any]]:
    """Observed headers that stayed unmapped, one row per document and header, summed."""

    totals: dict[tuple[str, str], int] = {}
    for item in items:
        key = (item.doc_id, item.observed_header)
        totals[key] = totals.get(key, 0) + item.occurrences
    return [
        {"doc_id": doc_id, "observed_header": header, "occurrences": count}
        for (doc_id, header), count in sorted(totals.items())
    ]


def claims_payload(
    statuses: dict[str, str],
    claims: list[Claim],
    records: list[dict[str, Any]],
    unmapped: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "statuses": dict(sorted(statuses.items())),
        "claims": [claim.model_dump(mode="json") for claim in claims],
        "records": records,
        "unmapped": unmapped or [],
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
