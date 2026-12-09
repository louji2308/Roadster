"""KMZ placemarks and schedule structure chainages as C1 claims.

``kmz_placemark`` claims carry the raw ``lon,lat`` text. ``structure_chainage`` claims carry
the design chainage in metres from a schedule table, keyed by the structure code that
starts the description (for example ``BR-02``).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, EmptyState, PdfLocation, SheetLocation

from roadster.extract.kmz import Placemark
from roadster.extract.pdf import Cell, Table
from roadster.ledger.chainage import ParseProblem, read_chainage
from roadster.ledger.confidence import EXACT_TEXT
from roadster.ledger.keys import document_local_key
from roadster.match.headers import map_headers
from roadster.match.patterns import pattern

PLACEMARK = "kmz_placemark"
STRUCTURE = "structure_chainage"
_CHAINAGE_TOKEN = re.compile(r"\d{1,4}\s*\+\s*\d{1,5}(?:[.,]\d+)?")


def strip_units(header: str) -> str:
    """Drop a units suffix, including a truncated one such as ``Chainage (k...``."""
    return header.split("(", 1)[0].rstrip(" .\u2026").strip()


def chainage_text(cell_text: str) -> str:
    """Return the chainage token inside a wrapped cell, e.g. ``H\\n5+200.000`` -> ``5+200.000``."""
    match = _CHAINAGE_TOKEN.search(cell_text)
    return match.group(0) if match else cell_text


def _claim_id(doc_id: str, revision: str, entity_type: str, key: str, attribute: str) -> str:
    return sha256(
        "\0".join([doc_id, revision, entity_type, key, attribute]).encode("utf-8")
    ).hexdigest()


def claims_from_placemarks(
    doc_id: str, revision: str, placemarks: Iterable[Placemark]
) -> list[Claim]:
    claims: list[Claim] = []
    for index, item in enumerate(placemarks):
        key = f"{item.name}#{index}"
        text = item.coordinates.strip()
        if not text:
            continue
        claims.append(
            Claim(
                id=_claim_id(doc_id, revision, PLACEMARK, key, "coordinates"),
                entity_type=PLACEMARK,
                entity_key=item.name.strip() or document_local_key(doc_id, f"placemark{index}"),
                attribute="coordinates",
                literal=text,
                value_text=text,
                basis=Basis.UNKNOWN,
                anchor=Anchor(
                    doc_id=doc_id,
                    revision=revision,
                    location=SheetLocation(sheet="placemarks", cell=f"row {index + 1}"),
                    extractor="kml",
                    confidence=EXACT_TEXT,
                ),
            )
        )
    return claims


def claims_from_structure_table(doc_id: str, revision: str, page: int, table: Table) -> list[Claim]:
    grid: dict[int, dict[int, Cell]] = {}
    for cell in table.cells:
        grid.setdefault(cell.row, {})[cell.column] = cell
    if not grid:
        return []
    header_row = min(grid)
    width = max(grid[header_row]) + 1
    labels = [grid[header_row][i].text if i in grid[header_row] else "" for i in range(width)]
    names = map_headers([strip_units(label) for label in labels]).names()
    if "chainage" not in names or "description" not in names:
        return []
    claims: list[Claim] = []
    for row_number in sorted(grid):
        if row_number == header_row:
            continue
        row = grid[row_number]
        description = row.get(names["description"])
        if description is None:
            continue
        code = pattern("structure_code_prefix").test(description.text)
        if code is None:
            continue
        chainage = row.get(names["chainage"])
        claims.append(
            _structure_claim(doc_id, revision, code.group(1), chainage, description, page)
        )
    return claims


def _structure_claim(
    doc_id: str,
    revision: str,
    code: str,
    chainage: Cell | None,
    description: Cell,
    page: int,
) -> Claim:
    """A chainage claim for one structure row; a blank or absent chainage is UNREADABLE."""

    cell = chainage if chainage is not None else description
    text = chainage.text if chainage is not None else ""
    parsed = read_chainage(chainage_text(text))
    base = {
        "id": _claim_id(doc_id, revision, STRUCTURE, code, "chainage"),
        "entity_type": STRUCTURE,
        "entity_key": code,
        "attribute": "chainage",
        "basis": Basis.DESIGN,
        "anchor": Anchor(
            doc_id=doc_id,
            revision=revision,
            location=PdfLocation(page=page, bbox=cell.bbox),
            extractor="pdfplumber",
            confidence=EXACT_TEXT,
        ),
    }
    if isinstance(parsed, ParseProblem):
        return Claim(**base, literal=text, empty_state=EmptyState.UNREADABLE)  # type: ignore[arg-type]
    return Claim(
        **base,  # type: ignore[arg-type]
        literal=str(parsed.metres),
        value_decimal=parsed.metres,
        chainage_m=parsed.metres,
        unit="m",
    )
