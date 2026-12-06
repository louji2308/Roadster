from dataclasses import replace

from roadster.engines.extra_b import engine
from tests.engines.conftest import SeedContext


def test_seed0_defect_anchors(seed0: SeedContext) -> None:
    claims = {c.id: c for c in seed0.claims}
    results = engine.run(seed0)
    expected = {
        "PREC-NUMERAL-WORDS": {"COST"},
        "BASIS-MIX": {"BR-02"},
        "STRUCTURE-MISSING": {"CD-04"},
        "STRUCTURE-EXTRA": {"BR-07"},
    }
    for rule, keys in expected.items():
        assert any(
            keys <= {claims[i].entity_key for i in c.claim_ids}
            for c in results
            if c.rule_id == rule
        )


def test_nil_and_subtotals_are_silent(seed0: SeedContext) -> None:
    claims = {c.id: c for c in seed0.claims}
    for candidate in engine.run(seed0):
        assert not any(
            claims[i].entity_key in {"SUB-TOTAL", "CARRIED-FWD"}
            or claims[i].value_text == "NIL"
            for i in candidate.claim_ids
        )


def test_no_structure_comparison_without_document_types(seed0: SeedContext) -> None:
    results = engine.run(replace(seed0, document_types={}))
    assert not any(c.rule_id.startswith("STRUCTURE-") for c in results)
