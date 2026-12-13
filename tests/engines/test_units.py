from __future__ import annotations

import pytest
from contracts.models import Basis, Mode, Verdict
from roadster.coverage import build_coverage
from roadster.engines.consistency import Consistency
from roadster.engines.precedence import PrecedenceEngine
from roadster.engines.units.engine import UnitMismatchEngine
from roadster.pipeline.engines import RunContext
from roadster.skeptic import run

from tests.known_answers.builders import claim


def test_unit_mismatch_reported() -> None:
    a = claim("a1", "length_m", number="100", doc="D1")
    a = a.model_copy(update={"unit": "m"})
    b = claim("b1", "length_m", number="100", doc="D2")
    b = b.model_copy(update={"unit": "km"})
    rc = RunContext(claims=(a, b), mode=Mode.REAL)
    out = UnitMismatchEngine().run(rc)
    assert len(out) == 1
    assert out[0].rule_id == "UNIT-MISMATCH"
    finding = run(out, rc.claims)[0]
    assert finding.verdict is Verdict.CONFLICT
    assert "Source A uses m. Source B uses km." in finding.observation_text
    assert "A is 100.00 m and B is 100000.00 m" in finding.observation_text
    assert finding.confidence_level != "HIGH"
    coverage = build_coverage(
        {"records": [
            {"doc_id": doc, "unit": "page", "ref": 1, "status": "read", "claims": 1, "reason": None}
            for doc in ("D1", "D2")
        ]},
        claims=rc.claims,
    )
    units = next(row for row in coverage["rules"] if row["rule_id"] == "UNIT-MISMATCH")
    assert (units["eligible"], units["checked"]) == (2, 2)


def test_same_unit_silent() -> None:
    a = claim("a1", "length_m", number="100", doc="D1").model_copy(update={"unit": "m"})
    b = claim("b1", "length_m", number="100", doc="D2").model_copy(update={"unit": "m"})
    rc = RunContext(claims=(a, b), mode=Mode.REAL)
    out = UnitMismatchEngine().run(rc)
    assert out == []


@pytest.mark.parametrize(("amount", "unit"), [("0.1", "km"), ("100", "rmt"), ("100", "M")])
def test_equivalent_units_are_silent_across_engines(amount: str, unit: str) -> None:
    a = claim("a1", "length_m", number="100", doc="D1").model_copy(update={"unit": "m"})
    b = claim("b1", "length_m", number=amount, doc="D2").model_copy(update={"unit": unit})
    ctx = RunContext(claims=(a, b))
    assert all(not engine.run(ctx) for engine in (UnitMismatchEngine(), Consistency(), PrecedenceEngine()))


def test_already_normalized_chainage_is_not_scaled_again() -> None:
    a = claim("a1", "chainage", text="0+100", chainage="100", doc="D1").model_copy(update={"unit": "m"})
    b = claim("b1", "chainage", text="0+100", chainage="100", doc="D2").model_copy(update={"unit": "km"})
    assert not UnitMismatchEngine().run(RunContext(claims=(a, b)))


def test_units_do_not_compare_existing_and_design_or_revisions() -> None:
    a = claim("a1", "length_m", number="100", doc="D1").model_copy(update={"unit": "m"})
    b = claim("b1", "length_m", number="2", doc="D2").model_copy(update={"unit": "km"})
    existing = b.model_copy(update={"basis": Basis.EXISTING})
    assert not UnitMismatchEngine().run(RunContext(claims=(a, existing)))
    assert not UnitMismatchEngine().run(RunContext(claims=(a, b), document_lineage={"D1": "D", "D2": "D"}))


def test_local_serial_numbers_are_not_cross_document_discrepancies() -> None:
    a = claim("a1", "serial_no", number="1", doc="D1")
    b = claim("b1", "serial_no", number="2", doc="D2")
    ctx = RunContext(claims=(a, b))
    assert not Consistency().run(ctx)
    assert not PrecedenceEngine().run(ctx)


def test_drift_and_precedence_share_one_review_item_for_the_exact_claim_pair() -> None:
    a = claim("a1", "length_m", number="100", doc="D1")
    b = claim("b1", "length_m", number="120", doc="D2")
    ctx = RunContext(claims=(a, b))
    candidates = Consistency().run(ctx) + PrecedenceEngine().run(ctx)
    assert {item.rule_id for item in candidates} == {"ATTR-DRIFT", "PREC-AMBIGUOUS"}
    findings = run(reversed(candidates), ctx.claims)
    assert len(findings) == 1
    assert findings[0].rule_id == "ATTR-DRIFT"
    assert findings[0].prediction_at_dpr_stage
    assert "PREC-AMBIGUOUS" in findings[0].observation_text
