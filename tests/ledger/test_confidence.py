"""Confidence of readings: unit tests for the measured scale."""

from __future__ import annotations

from dataclasses import dataclass

from roadster.ledger.confidence import EXACT_TEXT, TEXT_WITHOUT_POSITION, table_confidence


@dataclass
class _Cell:
    bbox: tuple[float, float, float, float] | None


def test_workbook_values_are_exact() -> None:
    assert table_confidence("openpyxl", [_Cell(None)]) == EXACT_TEXT


def test_positioned_pdf_text_is_exact() -> None:
    assert table_confidence("pdfplumber", [_Cell((0, 0, 1, 1)), _Cell((1, 0, 2, 1))]) == EXACT_TEXT


def test_pdf_text_without_position_is_lower() -> None:
    cells = [_Cell((0, 0, 1, 1)), _Cell(None)]
    assert table_confidence("pdfplumber", cells) == TEXT_WITHOUT_POSITION