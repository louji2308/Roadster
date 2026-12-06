"""Project identity (D15) on seed-0 and on hard negatives."""

from __future__ import annotations

from roadster.engines.identity import engine
from roadster.engines.identity.claims import claims_from_pdf_pages, claims_from_slides
from roadster.extract.pdf import Page, Word
from support import Ctx, load_seed0_claims


def _page(number: int, text: str) -> Page:
    return Page(
        number=number,
        words=(Word(text=text, page=number, bbox=(0.0, 0.0, 1.0, 1.0)),),
        kind="text",
        tables=(),
        characters=(),
    )


def _doc(doc_id: str, doc_type: str, text: str):
    return claims_from_pdf_pages(doc_id, "R3", doc_type, [_page(1, text)])


def test_seed0_flags_the_report_cover_code_only():
    candidates = engine.run(Ctx(load_seed0_claims()))
    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.family == "D15"
    assert candidate.reason_code == "PROJECT_CODE_OUTLIER"
    claim = next(c for c in load_seed0_claims() if c.id == candidate.claim_ids[0])
    assert claim.anchor.doc_id == "REPORT"
    assert claim.value_text == "NH-048"


def test_agreeing_documents_are_silent():
    claims = (
        _doc("SCH_B", "SCHEDULE_B", "NH-000")
        + _doc("REPORT", "REPORT", "NH-000")
        + _doc("DRAWING", "DRAWING", "NH-000")
    )
    assert engine.run(Ctx(claims)) == []


def test_no_majority_abstains():
    claims = _doc("SCH_B", "SCHEDULE_B", "NH-000") + _doc("SCH_C", "SCHEDULE_C", "NH-048")
    assert engine.run(Ctx(claims)) == []


def test_slide_codes_take_part_in_the_consensus():
    slides = [{"slide": 1, "text": "Project NH-048 summary"}]
    claims = (
        _doc("SCH_B", "SCHEDULE_B", "NH-000")
        + _doc("SCH_C", "SCHEDULE_C", "NH-000")
        + claims_from_slides("SLIDES", "R3", "SLIDES", slides)
    )
    candidates = engine.run(Ctx(claims))
    assert [c.reason_code for c in candidates] == ["PROJECT_CODE_OUTLIER"]
    assert len(candidates) == 1


def test_no_codes_means_nothing_to_compare():
    assert engine.run(Ctx(_doc("DRAWING", "DRAWING", "General arrangement"))) == []
