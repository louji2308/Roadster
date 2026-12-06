from __future__ import annotations

from pathlib import Path

from contracts.models import Candidate, Claim, DocType
from roadster.engines.extra_b import engine as extra_b
from roadster.ledger.claims import TableCell
from roadster.pipeline.extract import PackageDocument, _cost_claims
from tests.engines.conftest import SeedContext


def _report() -> PackageDocument:
    return PackageDocument(
        id="REPORT",
        type=DocType.REPORT,
        revision="R1",
        path=Path("report.pdf"),
        relative="report/report.pdf",
        format="pdf",
        sha256="",
        status="OK",
    )


def _row(index: int, label: str, value: str) -> list[TableCell]:
    top = 10.0 * index
    return [
        TableCell(row=index, column=0, text=label, bbox=(10.0, top, 100.0, top + 9.0)),
        TableCell(row=index, column=1, text=value, bbox=(110.0, top, 300.0, top + 9.0)),
    ]


def _summary(figures: str, words: str) -> list[TableCell]:
    return [
        *_row(0, "Project length (km)", "12.500"),
        *_row(1, "Estimated cost (Rs.)", figures),
        *_row(2, "Estimated cost in words", words),
    ]


def _extract_and_check(figures: str, words: str) -> tuple[list[Claim], list[Candidate]]:
    claims = _cost_claims(_report(), 3, 0, _summary(figures, words))
    return claims, extra_b.run(SeedContext(claims=tuple(claims)))


def _numeral_words(candidates: list[Candidate]) -> list[Candidate]:
    return [c for c in candidates if c.rule_id == "PREC-NUMERAL-WORDS"]


def test_words_and_figures_that_disagree_are_flagged() -> None:
    claims, candidates = _extract_and_check("3,80,00,000.00", "Rupees Three Crore Fifty Lakh only")
    by_id = {claim.id: claim for claim in claims}
    assert {claim.attribute for claim in claims} == {"cost_in_figures", "cost_in_words"}
    assert len({claim.entity_key for claim in claims}) == 1
    hits = _numeral_words(candidates)
    assert len(hits) == 1
    assert {by_id[i].attribute for i in hits[0].claim_ids} == {"cost_in_figures", "cost_in_words"}


def test_words_and_figures_that_agree_stay_silent() -> None:
    _, candidates = _extract_and_check("3,80,00,000.00", "Rupees Three Crore Eighty Lakh only")
    assert _numeral_words(candidates) == []


def test_unreadable_figures_abstain() -> None:
    _, candidates = _extract_and_check("3,80,0,000", "Rupees Three Crore Fifty Lakh only")
    assert _numeral_words(candidates) == []


def test_two_amounts_of_one_kind_in_a_table_abstain() -> None:
    table = [
        *_row(0, "Estimated cost (Rs.)", "3,80,00,000.00"),
        *_row(1, "Estimated cost in words", "Rupees Three Crore Fifty Lakh only"),
        *_row(2, "Estimated cost (Rs.)", "1,00,00,000.00"),
        *_row(3, "Estimated cost in words", "Rupees One Crore only"),
    ]
    assert _cost_claims(_report(), 3, 0, table) == []
