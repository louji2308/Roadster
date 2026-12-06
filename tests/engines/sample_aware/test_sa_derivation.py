"""Derivation chain (D20) on seed-0 and on hard negatives."""

from __future__ import annotations

from roadster.engines.derivation import engine
from roadster.engines.derivation.claims import claims_from_pages
from roadster.extract.pdf import Page, Word
from support import Ctx, entity_keys, load_seed0_claims


def _page(number: int, text: str) -> Page:
    return Page(
        number=number,
        words=(Word(text=text, page=number, bbox=(0.0, 0.0, 1.0, 1.0)),),
        kind="text",
        tables=(),
        characters=(),
    )


def _doc(doc_id: str, text: str):
    return claims_from_pages(doc_id, "R3", [_page(1, text)])


def test_seed0_flags_the_stated_length_only():
    claims = list(load_seed0_claims())
    candidates = [c for c in engine.run(Ctx(claims)) if c.family == "D20"]
    assert [c.reason_code for c in candidates] == ["LENGTH_DERIVATION_MISMATCH"]
    stated = next(c for c in claims if c.id == candidates[0].claim_ids[0])
    assert stated.entity_type == "stated_length"
    assert stated.anchor.doc_id == "REPORT"
    assert sorted(entity_keys(claims)[i] for i in candidates[0].claim_ids[1:]) == [
        "chainage_limits",
        "chainage_limits",
    ]


def test_length_consistent_with_limits_is_silent():
    claims = _doc("SCH_B", "Chainage limits 0+000 to 12+000 Structures proposed 25") + _doc(
        "REPORT", "Project length (km) 12.000 Total structures 24"
    )
    assert engine.run(Ctx(claims)) == []


def test_conflicting_limits_abstain():
    claims = _doc("SCH_B", "Chainage limits 0+000 to 12+000") + _doc(
        "REPORT", "Chainage limits 0+000 to 11+000 Project length (km) 12.000"
    )
    assert engine.run(Ctx(claims)) == []


def test_no_limits_abstain():
    assert engine.run(Ctx(_doc("REPORT", "Project length (km) 12.500"))) == []
