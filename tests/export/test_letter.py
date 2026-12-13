from __future__ import annotations

import io

import pdfplumber
from contracts.models import Finding
from roadster.export import build_context, build_letter_pdf
from roadster.export.model import EMPTY_LINE, MACHINE_LINE, NOT_AN_APPROVAL, PROTOTYPE_LINE

from tests.export.builders import findings

PROJECT = "SYN-PRJ-1"


def _text(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as document:
        pages = [page.extract_text() or "" for page in document.pages]
    return " ".join(" ".join(pages).split())


def _letter(items: list[Finding]) -> str:
    context = build_context(PROJECT, "REAL", items, lambda _id: "NOT_REVIEWED", [])
    return _text(build_letter_pdf(context))


def test_letter_carries_each_item_for_every_finding() -> None:
    items = findings()
    text = _letter(items)
    assert PROJECT in text
    assert MACHINE_LINE in text
    assert NOT_AN_APPROVAL in text
    assert PROTOTYPE_LINE in text
    for item in items:
        assert item.rule_id in text
        assert item.verdict.value in text
        assert item.severity.value.title() in text
        assert item.suggested_action in text
        assert item.observation_text in text
        for anchor in item.evidence_pair:
            assert f"{anchor.doc_id} rev {anchor.revision}, page 1" in text
    assert "10.00 m / 12.00 m" in text
    assert "10.50 m / 11.00 m" in text


def test_letter_states_governing_source_or_not_determined() -> None:
    items = findings()
    conflict, non_compliant = items
    assert conflict.governing_source is None
    assert non_compliant.governing_source == "SYN clause 1"
    text = _letter(items)
    assert "Governing source not determined" in text
    assert "Governing source SYN clause 1" in text


def test_letter_for_an_empty_run_says_so() -> None:
    text = _letter([])
    assert EMPTY_LINE in text
    assert MACHINE_LINE in text


def test_letter_carries_the_coverage_certificate_with_abstentions() -> None:
    from contracts.models import CoverageRecord

    record = CoverageRecord(
        rule_id="SYN-RULE-COVER",
        eligible=3,
        checked=2,
        unassessed=1,
        reviewed=0,
        abstained=["no bid date; limit not compared with a provision in force"],
    )
    context = build_context(PROJECT, "REAL", [], lambda _id: "NOT_REVIEWED", [record])
    text = _text(build_letter_pdf(context))
    assert "Coverage certificate" in text
    assert "SYN-RULE-COVER" in text
    assert "no bid date; limit not compared with a provision in force" in text
