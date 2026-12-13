"""P10-10: a disabled family is reported as disabled, never as a clean result. Built in code."""

from __future__ import annotations

from roadster.coverage import build_coverage, default_specs
from roadster.workspace.view import _disabled_families


def test_a_disabled_family_is_not_reported_as_checked() -> None:
    from contracts.models import Anchor, Basis, Claim, PdfLocation
    from roadster.coverage import RULE_INPUTS

    rule = "NUM-WORDS"
    spec = default_specs()[rule]
    attribute = sorted(RULE_INPUTS[rule].attributes)[0]
    claim = Claim(
        id="c1",
        entity_type="cost",
        entity_key="k",
        attribute=attribute,
        literal="x",
        value_text="x",
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id="DOC-A",
            revision="r1",
            location=PdfLocation(page=1, bbox=(0.0, 0.0, 1.0, 1.0)),
            extractor="t",
            confidence=1.0,
        ),
    )
    extraction = {
        "records": [
            {"doc_id": "DOC-A", "unit": "page", "ref": 1, "status": "read", "claims": 3, "reason": None}
        ]
    }
    result = build_coverage(extraction, claims=[claim], disabled_families=frozenset({spec.family}))
    row = next(item for item in result["rules"] if item["rule_id"] == rule)
    assert row["checked"] == 0
    assert "disabled for this run" in (row["unassessed_reason"] or "")


def test_the_disabled_set_is_read_from_the_run_note() -> None:
    notes = ["engines: ok", "ablation: families disabled for this run: ARITH, CHAINAGE; 4 candidate(s) removed"]
    assert _disabled_families(notes) == frozenset({"ARITH", "CHAINAGE"})


def test_no_ablation_note_disables_nothing() -> None:
    assert _disabled_families(["engines: ok"]) == frozenset()
