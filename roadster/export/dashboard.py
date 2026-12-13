"""One-page dashboard of saved findings, officer reviews and coverage for the same run."""

from __future__ import annotations

import io
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from functools import cache
from pathlib import Path

from contracts.models import (
    Anchor,
    CoverageRecord,
    CoverageUnit,
    Finding,
    PdfLocation,
    ReviewStatus,
    Severity,
    Verdict,
)
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from roadster.export.model import MACHINE_LINE

WIDTH, HEIGHT = landscape(A4)
MARGIN = 28
GAP = 12
BODY = WIDTH - 2 * MARGIN
PANEL = (BODY - 2 * GAP) / 3
INK = "#142E2D"
MUTED = "#425959"
BORDER = "#D6E2DE"
TRACK = "#E8EFED"
TEAL = "#007B68"
BLUE = "#365781"
AMBER = "#9B5B14"
SEVERITY_COLOURS = ("#A83840", "#AC4B22", "#82610F", BLUE)
UNIT_LABELS = {
    "page": "Pages", "sheet": "Sheets", "document": "Documents", "slide": "Slides", "placemarks": "Placemark sets",
}
ACTIVE = (ReviewStatus.OPEN, ReviewStatus.FOLLOW_UP)
ORDER = {severity: index for index, severity in enumerate(Severity)}
PRIORITY_LIMIT = 3
FAMILY_LIMIT = 5
HEADING_FONT = "SourceSerif4-Regular"
BODY_FONT = "Figtree-Regular"
BODY_BOLD = "Figtree-Bold"


@cache
def _register_fonts() -> None:
    fonts = Path(__file__).with_name("fonts")
    for name in (HEADING_FONT, BODY_FONT, BODY_BOLD):
        registerFont(TTFont(name, str(fonts / f"{name}.ttf")))


class Dashboard:
    """Draw in top-down coordinates so the fixed bounds are explicit and easy to verify."""

    def __init__(self, canvas: Canvas) -> None:
        self.canvas = canvas

    def text(
        self, x: float, y: float, value: str, *, size: float = 9, colour: str = INK,
        bold: bool = False, width: float | None = None, right: bool = False, heading: bool = False,
    ) -> None:
        font = HEADING_FONT if heading else BODY_BOLD if bold else BODY_FONT
        value = _fit(" ".join(value.split()), font, size, width)
        self.canvas.setFont(font, size)
        self.canvas.setFillColor(colour)
        draw = self.canvas.drawRightString if right else self.canvas.drawString
        draw(x, HEIGHT - y, value)

    def box(self, x: float, y: float, width: float, height: float, fill: str, border: str | None = None) -> None:
        self.canvas.setFillColor(fill)
        if border:
            self.canvas.setStrokeColor(border)
        self.canvas.roundRect(x, HEIGHT - y - height, width, height, 5, stroke=int(border is not None), fill=1)

    def bar(self, x: float, y: float, width: float, count: int, total: int, colour: str) -> None:
        self.canvas.setFillColor(TRACK)
        self.canvas.rect(x, HEIGHT - y - 5, width, 5, stroke=0, fill=1)
        if count and total:
            self.canvas.setFillColor(colour)
            self.canvas.rect(x, HEIGHT - y - 5, width * min(count, total) / total, 5, stroke=0, fill=1)

    def chart(
        self, x: float, y: float, rows: Sequence[tuple[str, int, str]], total: int, *, step: int = 16,
    ) -> None:
        for index, (label, count, colour) in enumerate(rows):
            line = y + index * step
            self.text(x, line, label, width=110)
            self.bar(x + 116, line - 6, PANEL - 172, count, total, colour)
            self.text(x + PANEL - 24, line, f"{count:,}", right=True, bold=True)


def _fit(value: str, font: str, size: float, width: float | None) -> str:
    if width is None or stringWidth(value, font, size) <= width:
        return value
    lo, hi = 0, len(value)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if stringWidth(value[:mid] + "…", font, size) <= width:
            lo = mid
        else:
            hi = mid - 1
    return value[:lo].rstrip() + "…"


def _label(value: str) -> str:
    return value.replace("_", " ").capitalize()


def _mix(d: Dashboard, findings: Sequence[Finding], x: float) -> None:
    severity = Counter(finding.severity for finding in findings)
    verdicts = Counter(finding.verdict for finding in findings)
    d.text(x, 213, "Severity", size=13, heading=True)
    d.chart(x, 235, [(_label(key), severity[key], colour) for key, colour in zip(Severity, SEVERITY_COLOURS, strict=True)], len(findings))
    d.text(x, 308, "Verdicts", size=13, heading=True)
    d.chart(x, 327, [(_label(key), verdicts[key], BLUE) for key in Verdict], len(findings), step=15)


def _families(d: Dashboard, findings: Sequence[Finding], reviews: Counter[ReviewStatus], x: float) -> None:
    families = Counter(finding.family.strip().upper() or "Unspecified" for finding in findings)
    ranked = sorted(families.items(), key=lambda row: (-row[1], row[0]))
    visible, rest = ranked[:FAMILY_LIMIT], ranked[FAMILY_LIMIT:]
    if rest:
        visible.append((f"Other ({len(rest)} families)", sum(count for _, count in rest)))
    d.text(x, 213, "Finding families", size=13, heading=True)
    if visible:
        d.chart(x, 235, [(label, count, TEAL) for label, count in visible], len(findings), step=13)
    else:
        d.text(x, 235, "No finding families recorded", colour=MUTED)
    d.text(x, 326, "Officer review", size=13, heading=True)
    review_order = (ReviewStatus.OPEN, ReviewStatus.FOLLOW_UP, ReviewStatus.CONFIRMED, ReviewStatus.RESOLVED, ReviewStatus.NOT_USEFUL)
    d.chart(x, 345, [(_label(key), reviews[key], AMBER if key in ACTIVE else TEAL) for key in review_order], len(findings), step=14)


def _coverage(d: Dashboard, records: Sequence[CoverageRecord], units: Iterable[CoverageUnit], x: float) -> None:
    d.text(x, 213, "What was assessed", size=13, heading=True)
    eligible = sum(record.eligible for record in records)
    checked = sum(record.checked for record in records)
    unassessed = sum(record.unassessed for record in records)
    if records:
        d.text(x, 234, f"{checked:,} of {eligible:,} eligible checks assessed", bold=True)
        d.bar(x, 240, PANEL - 24, checked, eligible, TEAL)
        d.text(x, 260, f"{unassessed:,} checks unassessed", colour=AMBER if unassessed else MUTED)
    else:
        d.text(x, 235, "No rule coverage recorded", colour=MUTED)

    counts: Counter[tuple[str, str]] = Counter((unit.unit, unit.status) for unit in units)
    d.text(x, 280, "Source coverage", size=10, heading=True)
    d.text(x + PANEL - 24, 280, "Read  /  Abstained", right=True, colour=MUTED, size=8)
    y = 297
    for key, label in UNIT_LABELS.items():
        read, abstained = counts[key, "read"], counts[key, "abstained"]
        if read or abstained:
            d.text(x, y, label)
            d.text(x + PANEL - 24, y, f"{read:,}  /  {abstained:,}", right=True, bold=True)
            y += 13
    if not counts:
        d.text(x, y, "No source coverage recorded", colour=MUTED)

    gaps = sorted((item for item in records if item.unassessed), key=lambda item: (-item.unassessed, item.rule_id))
    if gaps:
        d.text(x, 372, "Most unassessed checks", size=10, heading=True)
        for index, item in enumerate(gaps[:2]):
            d.text(x, 387 + index * 13, item.rule_id, width=PANEL - 76)
            d.text(x + PANEL - 24, 387 + index * 13, f"{item.unassessed:,}", right=True, bold=True, colour=AMBER)


def _source(anchor: Anchor) -> tuple[str, str]:
    location = anchor.location
    if isinstance(location, PdfLocation):
        return anchor.doc_id, f"p. {location.page}"
    return anchor.doc_id, f"{location.sheet} · {location.cell}"


def _priorities(d: Dashboard, rows: Sequence[tuple[Finding, ReviewStatus]]) -> None:
    active = [(finding, status) for finding, status in rows if status in ACTIVE]
    active.sort(key=lambda row: (ORDER[row[0].severity], row[1] != ReviewStatus.FOLLOW_UP, row[0].id))
    d.text(MARGIN, 445, "First to review", size=13, heading=True)
    d.text(WIDTH - MARGIN, 445, f"Showing {min(len(active), PRIORITY_LIMIT):,} of {len(active):,} open or follow-up", right=True, colour=MUTED)
    if not rows:
        d.text(MARGIN, 477, "This run raised no observations. See coverage for the checks performed.", colour=MUTED)
    elif not active:
        d.text(MARGIN, 477, "No observations are open or marked for follow-up.", colour=MUTED)
    for index, (finding, status) in enumerate(active[:PRIORITY_LIMIT]):
        y = 456 + index * 34
        d.box(MARGIN, y, BODY, 30, "#F5F8F7")
        d.text(MARGIN + 9, y + 12, finding.rule_id, bold=True, width=128)
        d.text(MARGIN + 9, y + 24, f"{_label(finding.severity)} · {_label(status)}", colour=MUTED, size=8)
        d.text(MARGIN + 148, y + 12, finding.id, bold=True, size=7.25, width=365)
        d.text(MARGIN + 148, y + 24, f"{_label(finding.verdict)} · {finding.observation_text}", size=8, width=365)
        for source_index, anchor in enumerate(finding.evidence_pair):
            doc, location = _source(anchor)
            line = y + 12 + source_index * 12
            d.text(MARGIN + 529, line, doc, size=8, width=151)
            d.text(WIDTH - MARGIN - 9, line, location, size=8, width=89, right=True, colour=MUTED)


def build_dashboard_pdf(
    project_code: str, mode: str, run_id: str, findings: Sequence[Finding],
    status_of: Callable[[str], ReviewStatus], coverage: Sequence[CoverageRecord], units: Iterable[CoverageUnit],
) -> bytes:
    _register_fonts()
    rows = [(finding, status_of(finding.id)) for finding in findings]
    reviews = Counter(status for _, status in rows)
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=(WIDTH, HEIGHT), pageCompression=1, initialFontName=BODY_FONT)
    canvas.setTitle(f"DPR review dashboard | {project_code}")
    canvas.setAuthor("Roadster")
    d = Dashboard(canvas)

    d.text(MARGIN, 37, "ROADSTER  /  DPR REVIEW", size=9, bold=True, colour=TEAL)
    d.text(WIDTH - MARGIN, 37, MACHINE_LINE, size=9, bold=True, right=True)
    d.text(MARGIN, 70, "DPR review dashboard", size=27, heading=True)
    d.text(MARGIN, 92, f"Project {project_code} · Run {run_id} · Data mode {mode}", size=10, colour=MUTED, width=BODY)

    tiles = (
        ("Observations raised", len(findings), INK),
        ("Open or follow-up", sum(reviews[key] for key in ACTIVE), AMBER),
        ("Confirmed", reviews[ReviewStatus.CONFIRMED], TEAL),
        ("Resolved", reviews[ReviewStatus.RESOLVED], BLUE),
    )
    tile_width = (BODY - 3 * GAP) / 4
    for index, (label, count, colour) in enumerate(tiles):
        x = MARGIN + index * (tile_width + GAP)
        d.box(x, 108, tile_width, 62, "#EDF5F1")
        d.text(x + 12, 129, label, size=10, heading=True, colour=MUTED)
        d.text(x + 12, 157, f"{count:,}", size=25, bold=True, colour=colour)

    columns = [MARGIN + index * (PANEL + GAP) for index in range(3)]
    for x in columns:
        d.box(x, 186, PANEL, 235, "#FFFFFF", BORDER)
    _mix(d, findings, columns[0] + 12)
    _families(d, findings, reviews, columns[1] + 12)
    _coverage(d, coverage, units, columns[2] + 12)
    _priorities(d, rows)

    d.text(MARGIN, 581, "Full findings and evidence · Draft review letter and Review workbook", size=8, colour=MUTED)
    d.text(WIDTH - MARGIN, 581, "1 / 1", size=8, colour=MUTED, right=True)
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()
