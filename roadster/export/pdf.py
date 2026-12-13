"""Draft review letter as a PDF (reportlab). One entry per finding, with its evidence and review status."""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from roadster.export.model import (
    EMPTY_LINE,
    MACHINE_LINE,
    NOT_AN_APPROVAL,
    PROTOTYPE_LINE,
    ExportContext,
)

INK = colors.black
BAND = colors.HexColor("#dceeff")


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], alignment=0, fontSize=18, leading=22),
        "notice": ParagraphStyle("notice", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=10),
        "body": ParagraphStyle("body", parent=base["Normal"], fontSize=9.5, leading=13),
        "heading": ParagraphStyle("heading", parent=base["Heading3"], fontSize=10.5, spaceBefore=8),
        "small": ParagraphStyle("small", parent=base["Normal"], fontSize=8, leading=10),
        "label": ParagraphStyle("label", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11),
        "cell": ParagraphStyle("cell", parent=base["Normal"], fontSize=8.5, leading=11),
    }


def _para(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text), style)


def _page_mark(canvas, document) -> None:  # type: ignore[no-untyped-def]
    canvas.saveState()
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(INK)
    canvas.drawRightString(A4[0] - 15 * mm, A4[1] - 10 * mm, MACHINE_LINE)
    canvas.drawString(15 * mm, 10 * mm, f"Page {canvas.getPageNumber()}")
    canvas.restoreState()


def build_letter_pdf(context: ExportContext) -> bytes:
    styles = _styles()
    story: list = [
        _para("Draft review letter \u2014 Roadster DPR validation", styles["title"]),
        _para(MACHINE_LINE, styles["notice"]),
        Spacer(1, 3 * mm),
        _para(f"Project {context.project_code} \u00b7 data mode {context.mode}", styles["body"]),
        _para(NOT_AN_APPROVAL, styles["body"]),
        Spacer(1, 3 * mm),
    ]
    if not context.rows:
        story.append(_para(EMPTY_LINE, styles["body"]))
    for index, row in enumerate(context.rows, start=1):
        story.append(
            _para(
                f"{index:02d}. {row.finding_id} \u00b7 {row.severity.title()} \u00b7 {row.verdict} "
                f"\u00b7 rule {row.rule_id}",
                styles["heading"],
            )
        )
        story.append(_para(MACHINE_LINE, styles["small"]))
        story.append(_para(row.observation, styles["body"]))
        cell = styles["cell"]
        table = Table(
            [
                [_para("Values", styles["label"]), _para(row.values, cell)],
                [_para("Comparison", styles["label"]), _para(row.comparison, cell)],
                [_para("Sources", styles["label"]), _para(row.sources, cell)],
                [_para("Evidence A", styles["label"]), _para(row.evidence_a, cell)],
                [_para("Evidence B", styles["label"]), _para(row.evidence_b, cell)],
                [_para("Governing source", styles["label"]), _para(row.governing_source, cell)],
                [_para("Rounding", styles["label"]), _para(row.rounding, cell)],
                [_para("Suggested action", styles["label"]), _para(row.suggested_action, cell)],
                [
                    _para("Confidence (categorical level, not a probability)", styles["label"]),
                    _para(row.confidence_level, cell),
                ],
                [_para("Review status", styles["label"]), _para(row.review_status, cell)],
            ],
            colWidths=[34 * mm, 136 * mm],
            splitInRow=1,
        )
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BACKGROUND", (0, 0), (0, -1), BAND),
                    ("GRID", (0, 0), (-1, -1), 0.5, INK),
                ]
            )
        )
        story.extend([Spacer(1, 1.5 * mm), table, Spacer(1, 3 * mm)])
    story.append(Spacer(1, 3 * mm))
    story.append(_para("Coverage certificate", styles["heading"]))
    story.append(_para(MACHINE_LINE, styles["small"]))
    if not context.coverage:
        story.append(_para("no rule was assessed in this run", styles["body"]))
    else:
        head = [_para(text, styles["label"]) for text in ("Rule", "Eligible", "Checked", "Unassessed", "Reviewed", "Abstained")]
        cell = styles["cell"]
        rows = [head]
        for line in context.coverage:
            rows.append(
                [
                    _para(line.rule_id, cell),
                    _para(str(line.eligible), cell),
                    _para(str(line.checked), cell),
                    _para(str(line.unassessed), cell),
                    _para(str(line.reviewed), cell),
                    _para("; ".join(line.abstained) if line.abstained else "none", cell),
                ]
            )
        table = Table(
            rows, colWidths=[38 * mm, 16 * mm, 16 * mm, 20 * mm, 16 * mm, 64 * mm],
            repeatRows=1, splitInRow=1,
        )
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.5, INK)]))
        story.append(table)
    story.append(Spacer(1, 3 * mm))
    story.append(_para(PROTOTYPE_LINE, styles["small"]))
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title=f"Draft review letter {context.project_code}",
        author="Roadster",
    )
    document.build(story, onFirstPage=_page_mark, onLaterPages=_page_mark)
    return buffer.getvalue()
