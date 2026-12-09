"""How sure a reading is, by how it was read. There is no OCR: every value comes from a text layer
or an XML/workbook value, so the scale is set by whether the source position is known.
"""

from __future__ import annotations

from collections.abc import Iterable

EXACT_TEXT = 1.0
TEXT_WITHOUT_POSITION = 0.8


def table_confidence(extractor: str, cells: Iterable[object]) -> float:
    """Confidence of a table's cells: workbook values are exact; PDF text is exact when positioned."""
    if extractor == "openpyxl":
        return EXACT_TEXT
    positioned = all(getattr(cell, "bbox", None) is not None for cell in cells)
    return EXACT_TEXT if positioned else TEXT_WITHOUT_POSITION