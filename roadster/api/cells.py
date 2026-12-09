"""Workbook evidence: the anchored cell and its row neighbours, read without evaluating formulas."""

from __future__ import annotations

from pathlib import Path

from contracts.models import EvidenceCell
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.utils.cell import coordinate_from_string

from roadster.extract.workbook import WorkbookCell, extract_workbook
from roadster.workspace.errors import WorkspaceError

UNAVAILABLE = "EVIDENCE_CELLS_UNAVAILABLE"


def neighbourhood(path: Path, sheet: str, coordinate: str) -> list[EvidenceCell]:
    try:
        letters, row = coordinate_from_string(coordinate)
    except ValueError as exc:
        raise WorkspaceError(UNAVAILABLE, f"{coordinate!r} is not a cell address") from exc
    column = column_index_from_string(letters)
    anchor = f"{get_column_letter(column)}{row}"
    try:
        cells = extract_workbook(path)
    except Exception as exc:
        raise WorkspaceError(
            UNAVAILABLE, f"the workbook cannot be read ({type(exc).__name__})"
        ) from exc
    in_sheet = {cell.cell: cell for cell in cells if cell.sheet == sheet}
    if not in_sheet:
        raise WorkspaceError(UNAVAILABLE, f"the workbook has no cells on sheet {sheet!r}")
    evidence: list[EvidenceCell] = []
    for offset in (-1, 0, 1):
        if column + offset < 1:
            continue
        name = f"{get_column_letter(column + offset)}{row}"
        found = in_sheet.get(name)
        if found is not None:
            evidence.append(_evidence_cell(found))
        elif name == anchor:
            evidence.append(EvidenceCell(cell=name, literal=""))
    return evidence


def _evidence_cell(cell: WorkbookCell) -> EvidenceCell:
    if cell.formula is not None:
        cached = "" if cell.cached_value is None else str(cell.cached_value)
        return EvidenceCell(cell=cell.cell, literal=cached, formula=cell.formula)
    return EvidenceCell(cell=cell.cell, literal="" if cell.value is None else str(cell.value))
