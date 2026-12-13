from __future__ import annotations

import io

import pdfplumber
from contracts.models import CoverageRecord, CoverageUnit, ReviewStatus, Severity
from roadster.export import build_dashboard_pdf
from roadster.export.model import MACHINE_LINE

from tests.export.builders import findings


def test_dashboard_compacts_thousands_of_findings_and_records_coverage() -> None:
    prototype = findings()[0]
    priority_id = "0" * 64 + "~a3b9b5a6"
    items = [prototype.model_copy(update={
        "id": priority_id if index == 4139 else f"CASE-{index:04d}", "family": f"RULE-FAMILY-{index % 9}",
        "severity": Severity.CRITICAL if index == 4139 else Severity.MINOR,
        "observation_text": "A long finding across multiple sources. " * 50,
    }) for index in range(4140)]
    coverage = [CoverageRecord(rule_id="RULE-COVERAGE", eligible=18, checked=11, unassessed=7, reviewed=0)]
    units = [
        CoverageUnit(doc_id="a", unit="page", ref=1, status="abstained", claims=0),
        CoverageUnit(doc_id="b", unit="page", ref=1, status="abstained", claims=0),
        CoverageUnit(doc_id="c", unit="sheet", ref="Cost", status="read", claims=3),
    ]
    pdf = build_dashboard_pdf("LAYOUT-TEST", "REAL", "RUN-1", items, lambda _: ReviewStatus.OPEN, coverage, units)
    with pdfplumber.open(io.BytesIO(pdf)) as document:
        [page] = document.pages
        text = " ".join((page.extract_text() or "").split())
    assert MACHINE_LINE in text
    assert "Other (4 families) 1,840" in text
    assert "11 of 18 eligible checks assessed" in text
    assert "7 checks unassessed" in text
    assert "Pages 0 / 2" in text and "Sheets 1 / 0" in text
    assert "Showing 3 of 4,140 open or follow-up" in text
    assert text.index(priority_id) < text.index("CASE-0000")
    assert "CASE-0001" in text and "CASE-0002" not in text


def test_dashboard_distinguishes_no_findings_from_absent_coverage() -> None:
    pdf = build_dashboard_pdf("LAYOUT-TEST", "REAL", "RUN-2", [], lambda _: ReviewStatus.OPEN, [], [])
    with pdfplumber.open(io.BytesIO(pdf)) as document:
        [page] = document.pages
        text = page.extract_text() or ""
        font_names = {word["text"]: word["fontname"].split("+")[-1] for word in page.extract_words(extra_attrs=["fontname"])}
    assert "This run raised no observations" in text
    assert "No rule coverage recorded" in text
    assert "No source coverage recorded" in text
    assert font_names["dashboard"] == "SourceSerif4-Regular"
    assert "SourceSerif4-Bold" not in font_names.values()
    assert font_names["Inconclusive"] == "Figtree-Regular"
    assert font_names["MACHINE-GENERATED"] == "Figtree-Bold"
