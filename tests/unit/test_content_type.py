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


def test_inventory_types_an_unnamed_pdf_from_its_title_page(tmp_path: Path) -> None:
    from roadster.workspace.packages import inventory

    _pdf(tmp_path / "scan_0001.pdf", ["Schedule B", "Structures on the alignment"])
    _pdf(tmp_path / "scan_0002.pdf", ["Traffic survey notes", "sheet 3"])
    _pdf(tmp_path / "scan_0003.pdf", ["Schedule A and Schedule B combined"])
    _pdf(tmp_path / "Schedule C sheet.pdf", ["Detailed Project Report"])
    by_name = {item.path: item for item in inventory(tmp_path)}

    typed = by_name["scan_0001.pdf"]
    assert typed.document_type == DocType.SCHEDULE_B.value
    assert typed.type_reason is not None and "title phrase" in typed.type_reason

    unknown = by_name["scan_0002.pdf"]
    assert unknown.document_type == DocType.OTHER.value
    assert unknown.type_reason is not None and "stays OTHER" in unknown.type_reason

    ambiguous = by_name["scan_0003.pdf"]
    assert ambiguous.document_type == DocType.OTHER.value
    assert ambiguous.type_reason is not None and "more than one type" in ambiguous.type_reason

    # A name that already gives a type is never overridden by the page text.
    named = by_name["Schedule C sheet.pdf"]
    assert named.document_type == DocType.SCHEDULE_C.value
    assert named.type_reason is None


def test_an_officer_confirmed_type_replaces_the_inferred_one_and_drops_its_reason(
    tmp_path: Path,
) -> None:
    from roadster.workspace.packages import apply_confirmed_types, inventory

    _pdf(tmp_path / "scan_0001.pdf", ["Schedule B"])
    items = inventory(tmp_path)
    confirmed = apply_confirmed_types(items, {"scan_0001.pdf": DocType.REPORT})
    assert confirmed[0].document_type == DocType.REPORT.value


def test_first_page_text_reads_only_the_first_page(tmp_path: Path) -> None:
    from roadster.workspace.content_type import first_page_text

    path = tmp_path / "two.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.drawString(72, 800, "First page title")
    pdf.showPage()
    pdf.drawString(72, 800, "Second page text")
    pdf.showPage()
    pdf.save()
    text = first_page_text(path)
    assert "First page title" in text and "Second page" not in text
