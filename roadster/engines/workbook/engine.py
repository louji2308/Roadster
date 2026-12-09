"""Workbook integrity: error cells, sub-total recomputation, hard-coded overrides.

Reads ``workbook_cell`` claims, emits ``Candidate``s only. Formulas are never evaluated;
sub-totals are recomputed from the component ``Amount`` cells in ``Decimal``.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from contracts.models import Candidate, Claim, Mode, SheetLocation
from contracts.protocols import RunContext, register_engine
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string

from roadster.match.headers import map_headers

ERROR_VALUES = frozenset({"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"})
SUBTOTAL_CODES = frozenset({"SUB-TOTAL"})
CARRIED_CODES = frozenset({"CARRIED-FWD"})
TOLERANCE = Decimal("0.005")
HEADER_ROW = 1
MIN_FORMULAS_FOR_COLUMN = 2


@dataclass
class _Row:
    cells: dict[int, Claim] = field(default_factory=dict)


def _strip_units(header: str) -> str:
    return header.split("(", 1)[0].rstrip(" .\u2026").strip()


def _coordinate(cell: str) -> tuple[int, int]:
    column, row = coordinate_from_string(cell)
    return row, column_index_from_string(column)


def _numeric(claim: Claim | None) -> Decimal | None:
    if claim is None or claim.attribute != "value":
        return None
    return claim.value_decimal


@register_engine("sample_aware.workbook", ("WORKBOOK-ERROR",))
class WorkbookIntegrityEngine:
    def __init__(self, mode: Mode = Mode.REAL) -> None:
        self.mode = mode

    def run(self, ctx: RunContext) -> list[Candidate]:
        cells = [c for c in ctx.claims if c.entity_type == "workbook_cell"]
        candidates = [
            self._candidate("WORKBOOK-ERROR", "ERROR_CELL", [c.id])
            for c in cells
            if c.attribute == "error" or c.value_text in ERROR_VALUES
        ]
        sheets: dict[tuple[str, str], dict[int, _Row]] = defaultdict(lambda: defaultdict(_Row))
        for claim in cells:
            location = claim.anchor.location
            if not isinstance(location, SheetLocation):
                continue
            row, column = _coordinate(location.cell)
            sheets[(claim.anchor.doc_id, location.sheet)][row].cells[column] = claim
        for rows in sheets.values():
            candidates.extend(self._sheet(rows))
        return candidates

    def _sheet(self, rows: dict[int, _Row]) -> list[Candidate]:
        header = rows.get(HEADER_ROW)
        if header is None:
            return []
        width = max(header.cells, default=0)
        labels = [
            (header.cells[i].value_text or "") if i in header.cells else ""
            for i in range(1, width + 1)
        ]
        names = map_headers([_strip_units(label) for label in labels]).names()
        if "amount" not in names:
            return []
        amount_col = names["amount"] + 1
        code_col = names.get("item_code")
        out = self._subtotals(rows, amount_col, None if code_col is None else code_col + 1)
        out.extend(self._hard_coded_in_formula_columns(rows))
        return out

    def _subtotals(
        self, rows: dict[int, _Row], amount_col: int, code_col: int | None
    ) -> list[Candidate]:
        out: list[Candidate] = []
        running = Decimal(0)
        recomputable = True
        for row_number in sorted(rows):
            if row_number <= HEADER_ROW:
                continue
            row = rows[row_number]
            code = row.cells[code_col].value_text if code_col and code_col in row.cells else None
            code = (code or "").strip().upper()
            amount = row.cells.get(amount_col)
            if code in SUBTOTAL_CODES:
                total = _numeric(amount)
                if (
                    amount is not None
                    and total is not None
                    and recomputable
                    and abs(total - running) > TOLERANCE
                ):
                    out.append(self._candidate("WORKBOOK-ERROR", "SUBTOTAL_MISMATCH", [amount.id]))
                running = Decimal(0)
                recomputable = True
                continue
            if code in CARRIED_CODES or not row.cells:
                continue
            if amount is not None and amount.attribute == "error":
                recomputable = False
            value = _numeric(amount)
            if value is not None:
                running += value
        return out

    def _hard_coded_in_formula_columns(self, rows: dict[int, _Row]) -> list[Candidate]:
        columns: dict[int, list[Claim]] = defaultdict(list)
        for row_number, row in rows.items():
            if row_number <= HEADER_ROW:
                continue
            for column, claim in row.cells.items():
                columns[column].append(claim)
        out: list[Candidate] = []
        for claims in columns.values():
            formulas = [c for c in claims if c.attribute == "formula"]
            constants = [
                c for c in claims if c.attribute == "value" and c.value_decimal is not None
            ]
            if len(formulas) >= MIN_FORMULAS_FOR_COLUMN:
                out.extend(
                    self._candidate("WORKBOOK-ERROR", "HARDCODED_IN_FORMULA_COLUMN", [c.id])
                    for c in constants
                )
        return out

    def _candidate(self, rule_id: str, reason: str, claim_ids: list[str]) -> Candidate:
        return Candidate(
            rule_id=rule_id,
            family=rule_id,
            claim_ids=claim_ids,
            reason_code=reason,
            mode=self.mode,
        )


engine = WorkbookIntegrityEngine()
