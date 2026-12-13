from __future__ import annotations

import io

import pdfplumber
from contracts.models import Finding
from roadster.export import build_context, build_letter_pdf
from roadster.export.model import (
    COMPARISON_UNAVAILABLE,
    EMPTY_LINE,
    MACHINE_LINE,
    NO_CALCULATION,
    NOT_AN_APPROVAL,
    PROTOTYPE_LINE,
)

from tests.export.builders import calculated, findings
from tests.skeptic.factories import claim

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


def test_letter_can_split_a_detail_taller_than_one_page() -> None:
    finding = findings()[0].model_copy(update={"suggested_action": "Check source evidence. " * 300 + "Final instruction."})
    context = build_context(PROJECT, "REAL", [finding], lambda _: "OPEN", [])
    with pdfplumber.open(io.BytesIO(build_letter_pdf(context))) as document:
        assert len(document.pages) > 1
        pages = [page.extract_text() or "" for page in document.pages]
        assert all(MACHINE_LINE in page for page in pages)
        assert "Final instruction." in " ".join(pages)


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


def test_letter_reads_back_the_comparison_and_every_operand_source() -> None:
    items, claims = calculated()
    status = {items[0].id: "OPEN", items[1].id: "FOLLOW_UP"}
    context = build_context(PROJECT, "REAL", items, lambda item: status[item], [], claims=claims)
    text = _text(build_letter_pdf(context))

    length, line = context.rows
    assert length.comparison in text and line.comparison in text
    assert "stated length 4.999 km; computed length 5.000 km" in text
    assert "(end chainage 5000 m - start chainage 0 m) / 1000" in text
    assert "stated amount 12; calculated amount 10.00 = quantity 2 x rate 5" in text
    # Each operand carries its own locator, including the ones outside the evidence pair.
    for source in (
        "stated length: 4.999 km (SYN-DOC-A rev SYN-REV-1, page 1)",
        "end chainage: 5000 m (SYN-DOC-A rev SYN-REV-1, page 3)",
        "start chainage: 0 m (SYN-DOC-A rev SYN-REV-1, page 2)",
        "stated amount: 12 (SYN-DOC-BOQ rev SYN-REV-1, page 4)",
        "quantity: 2 (SYN-DOC-BOQ rev SYN-REV-1, page 5)",
        "rate: 5 (SYN-DOC-BOQ rev SYN-REV-1, page 6)",
    ):
        assert source in text
    # The finding ID, review status and machine label stay on the entry.
    for item, review in zip(items, ("OPEN", "FOLLOW_UP"), strict=True):
        assert item.id in text
        assert review in text
    assert MACHINE_LINE in text


def test_letter_says_when_a_finding_is_not_a_calculation_or_its_claims_are_missing() -> None:
    items = findings()
    claims = [
        claim("a", "10.00", entity="SYN-CH-001", doc_id="SYN-DOC-A"),
        claim("b", "12.00", entity="SYN-CH-001", doc_id="SYN-DOC-B"),
        claim("c", "10.50", entity="SYN-CH-002", doc_id="SYN-DOC-A"),
        claim("d", "11.00", entity="SYN-CH-002", doc_id="SYN-DOC-B"),
    ]
    direct = build_context(PROJECT, "REAL", items, lambda _id: "NOT_REVIEWED", [], claims=claims)
    assert {row.comparison for row in direct.rows} == {NO_CALCULATION}
    assert NO_CALCULATION in _text(build_letter_pdf(direct))

    absent = build_context(PROJECT, "REAL", items, lambda _id: "NOT_REVIEWED", [])
    assert {row.comparison for row in absent.rows} == {COMPARISON_UNAVAILABLE}
    # Without the claims the pair anchors still locate the two cited values.
    assert all("SYN-DOC-A rev SYN-REV-1, page 1" in row.sources for row in absent.rows)
