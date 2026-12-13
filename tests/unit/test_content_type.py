"""P10-02: a type suggestion from page-1 title text. Every PDF is built in code."""

from __future__ import annotations

from pathlib import Path

from contracts.models import DocType
from reportlab.pdfgen import canvas
from roadster.workspace.content_type import suggest_from_text, suggest_type


def _pdf(path: Path, lines: list[str]) -> Path:
    pdf = canvas.Canvas(str(path))
    y = 800
    for line in lines:
        pdf.drawString(72, y, line)
        y -= 20
    pdf.showPage()
    pdf.save()
    return path


def test_a_single_title_phrase_suggests_its_type() -> None:
    result = suggest_from_text("Schedule B - Structures on the alignment")
    assert result.suggested is DocType.SCHEDULE_B


def test_the_detailed_project_report_title_suggests_report() -> None:
    assert suggest_from_text("Detailed Project Report: NH widening").suggested is DocType.REPORT


def test_two_types_in_one_title_give_no_suggestion() -> None:
    result = suggest_from_text("Schedule A and Schedule B combined")
    assert result.suggested is None
    assert "more than one type" in result.reason


def test_a_title_with_no_known_phrase_stays_other() -> None:
    result = suggest_from_text("Traffic survey notes, sheet 3")
    assert result.suggested is None
    assert "stays OTHER" in result.reason


def test_the_combined_schedules_title_is_schedule_set_not_a_single_schedule() -> None:
    assert suggest_from_text("Schedules (A, B, C & D)").suggested is DocType.SCHEDULE_SET


def test_a_pdf_title_is_read_from_page_one(tmp_path: Path) -> None:
    path = _pdf(tmp_path / "unnamed.pdf", ["Schedule C", "Items 1 to 40"])
    assert suggest_type(path).suggested is DocType.SCHEDULE_C


def test_a_non_pdf_gets_no_content_suggestion(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("Schedule A", encoding="utf-8")
    assert suggest_type(path).suggested is None
