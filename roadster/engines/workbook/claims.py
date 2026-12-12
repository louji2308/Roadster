"""Turn extracted workbook cells into C1 claims (entity type ``workbook_cell``)."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, SheetLocation

from roadster.extract.workbook import WorkbookCell
from roadster.ledger.confidence import EXACT_TEXT

ENTITY_TYPE = "workbook_cell"
EXTRACTOR = "openpyxl"
ERROR_VALUES = frozenset({"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"})


def _claim(
    doc_id: str,
    revision: str,
    cell: WorkbookCell,
    attribute: str,
    *,
    text: str | None = None,
    number: Decimal | None = None,
) -> Claim:
    key = f"{cell.sheet}!{cell.cell}"
    claim_id = sha256(
        "\0".join([doc_id, revision, ENTITY_TYPE, key, attribute]).encode("utf-8")
    ).hexdigest()
    return Claim(
        id=claim_id,
        entity_type=ENTITY_TYPE,
        entity_key=key,
        attribute=attribute,
        literal=text if text is not None else str(number),
        value_decimal=number,
        value_text=text,
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id=doc_id,
            revision=revision,
            location=SheetLocation(sheet=cell.sheet, cell=cell.cell),
            extractor=EXTRACTOR,
            confidence=EXACT_TEXT,
        ),
    )


def claims_from_workbook(doc_id: str, revision: str, cells: Iterable[WorkbookCell]) -> list[Claim]:
    claims: list[Claim] = []
    for cell in cells:
        if cell.is_error:
            claims.append(_claim(doc_id, revision, cell, "error", text=str(cell.value)))
        elif cell.formula is not None:
            claims.append(_claim(doc_id, revision, cell, "formula", text=str(cell.formula)))
            cached = cell.cached_value
            if isinstance(cached, str) and cached.strip().upper() in ERROR_VALUES:
                claims.append(_claim(doc_id, revision, cell, "error", text=cached.strip()))
            elif isinstance(cached, bool) or cached is None:
                continue
            elif isinstance(cached, int | float | Decimal):
                claims.append(_claim(doc_id, revision, cell, "cached", number=Decimal(str(cached))))
            elif str(cached).strip():
                claims.append(_claim(doc_id, revision, cell, "cached", text=str(cached).strip()))
        elif isinstance(cell.value, bool) or cell.value is None:
            if cell.value is not None:
                claims.append(_claim(doc_id, revision, cell, "value", text=str(cell.value)))
        elif isinstance(cell.value, int | float | Decimal):
            claims.append(_claim(doc_id, revision, cell, "value", number=Decimal(str(cell.value))))
        else:
            text = str(cell.value).strip()
            if text:
                claims.append(_claim(doc_id, revision, cell, "value", text=text))
    return claims
