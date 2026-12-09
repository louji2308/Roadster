"""Turn interval-table rows into C1 claims (entity type ``tcs_interval``).

Each data row becomes one entity with a document-local key, since intervals have no shared key.
Chainages are read with the exact ledger parser; an unreadable chainage becomes an explicit
empty state, not a skip.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, EmptyState, PdfLocation

from roadster.extract.pdf import Cell, Table
from roadster.ledger.chainage import ParseProblem, read_chainage
from roadster.ledger.confidence import EXACT_TEXT
from roadster.ledger.keys import document_local_key
from roadster.match.headers import map_headers

ENTITY_TYPE = "tcs_interval"
EXTRACTOR = "pdfplumber"


_CHAINAGE_TOKEN = re.compile(r"\d{1,4}\s*\+\s*\d{1,5}(?:[.,]\d+)?")


def strip_units(header: str) -> str:
    """Drop a units suffix, including a truncated one such as ``From (km+...``."""
    return header.split("(", 1)[0].rstrip(" .\u2026").strip()


def chainage_text(cell_text: str) -> str:
    """Return the chainage token inside a wrapped cell, e.g. ``H\\n5+200.000`` -> ``5+200.000``."""
    match = _CHAINAGE_TOKEN.search(cell_text)
    return match.group(0) if match else cell_text


def _number(text: str) -> Decimal | None:
    try:
        return Decimal(text.replace(",", "").strip())
    except InvalidOperation:
        return None


def claims_from_table(doc_id: str, revision: str, page: int, table: Table) -> list[Claim]:
    grid: dict[int, dict[int, Cell]] = {}
    for item in table.cells:
        grid.setdefault(item.row, {})[item.column] = item
    if not grid:
        return []
    header_row = min(grid)
    width = max(grid[header_row]) + 1
    labels = [grid[header_row][i].text if i in grid[header_row] else "" for i in range(width)]
    names = map_headers([strip_units(label) for label in labels]).names()
    if not {"chainage_from", "chainage_to"} <= names.keys():
        return []
    claims: list[Claim] = []
    for row_number in sorted(grid):
        if row_number == header_row:
            continue
        row = grid[row_number]
        key = document_local_key(doc_id, f"r{row_number}")
        serial = row.get(names.get("serial_no", -1))
        if serial is not None and serial.text.strip():
            claims.append(_text_claim(doc_id, revision, key, "interval_id", serial, page))
        for attribute in ("chainage_from", "chainage_to"):
            cell = row.get(names[attribute])
            if cell is not None:
                claims.append(_chainage_claim(doc_id, revision, key, attribute, cell, page))
        length = row.get(names.get("length_m", -1))
        number = None if length is None else _number(length.text)
        if length is not None and number is not None:
            claims.append(_number_claim(doc_id, revision, key, "length_m", length, page, number))
    return claims


def _base(
    doc_id: str, revision: str, key: str, attribute: str, cell: Cell, page: int
) -> dict[str, object]:
    claim_id = sha256(
        "\0".join([doc_id, revision, ENTITY_TYPE, key, attribute]).encode("utf-8")
    ).hexdigest()
    return {
        "id": claim_id,
        "entity_type": ENTITY_TYPE,
        "entity_key": key,
        "attribute": attribute,
        "basis": Basis.UNKNOWN,
        "anchor": Anchor(
            doc_id=doc_id,
            revision=revision,
            location=PdfLocation(page=page, bbox=cell.bbox),
            extractor=EXTRACTOR,
            confidence=EXACT_TEXT,
        ),
    }


def _text_claim(
    doc_id: str, revision: str, key: str, attribute: str, cell: Cell, page: int
) -> Claim:
    text = cell.text.strip()
    return Claim(
        **_base(doc_id, revision, key, attribute, cell, page),  # type: ignore[arg-type]
        literal=text,
        value_text=text,
    )


def _number_claim(
    doc_id: str, revision: str, key: str, attribute: str, cell: Cell, page: int, number: Decimal
) -> Claim:
    return Claim(
        **_base(doc_id, revision, key, attribute, cell, page),  # type: ignore[arg-type]
        literal=str(number),
        value_decimal=number,
        unit="m",
    )


def _chainage_claim(
    doc_id: str, revision: str, key: str, attribute: str, cell: Cell, page: int
) -> Claim:
    parsed = read_chainage(chainage_text(cell.text))
    base = _base(doc_id, revision, key, attribute, cell, page)
    if isinstance(parsed, ParseProblem):
        return Claim(
            **base,  # type: ignore[arg-type]
            literal=cell.text,
            empty_state=EmptyState.UNREADABLE,
        )
    return Claim(
        **base,  # type: ignore[arg-type]
        literal=str(parsed.metres),
        value_decimal=parsed.metres,
        chainage_m=parsed.metres,
        unit="m",
    )
