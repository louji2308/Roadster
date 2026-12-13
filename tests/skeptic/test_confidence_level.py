from __future__ import annotations

from contracts.models import Basis, Claim, Finding, Verdict
from roadster.skeptic import SkepticContext, run, run_checks
from roadster.skeptic.verdict import confidence_level

from tests.skeptic.factories import candidate, claim


def _four_readings(*, design_basis: bool = False) -> list[Claim]:
    basis = Basis.DESIGN if design_basis else Basis.EXISTING
    return [
        claim("a1", "10.00", extractor="ext-a"),
        claim("a2", "10.00", extractor="ext-b"),
        claim("b1", "12.00", doc_id="SYN-DOC-B", extractor="ext-a", basis=basis),
        claim("b2", "12.00", doc_id="SYN-DOC-B", extractor="ext-b", basis=basis),
    ]


def test_finding_carries_a_level_and_no_numeric_confidence() -> None:
    assert "confidence" not in Finding.model_fields
    assert "confidence_level" in Finding.model_fields


def test_high_when_exact_text_reads_agree_and_no_check_refutes() -> None:
    [finding] = run([candidate("a1", "b1")], _four_readings())
    assert finding.verdict is Verdict.CONFLICT
    assert finding.confidence_level == "HIGH"


def test_medium_when_anchors_have_text_without_position() -> None:
    claims = [
        claim("a", "10.00", extractor="ext-a", confidence=0.8),
        claim("b", "12.00", doc_id="SYN-DOC-B", extractor="ext-b", confidence=0.8),
    ]
    [finding] = run([candidate("a", "b")], claims)
    assert finding.confidence_level == "MEDIUM"


def test_low_when_a_refutation_reclassifies_an_otherwise_strong_pair() -> None:
    [finding] = run([candidate("a1", "b1")], _four_readings(design_basis=True))
    assert finding.verdict is Verdict.LEGITIMATE_DIFFERENCE
    assert finding.confidence_level == "LOW"


def test_low_when_readings_are_identical_and_the_verdict_is_inconclusive() -> None:
    [finding] = run([candidate("a", "b")], [claim("a", "10.00"), claim("b", "10.00")])
    assert finding.verdict is Verdict.INCONCLUSIVE
    assert finding.confidence_level == "LOW"


def test_confidence_level_maps_score_reads_and_checks_to_one_level() -> None:
    readings = _four_readings()
    checks = run_checks(candidate("a1", "a2", "b1", "b2"), readings, SkepticContext())
    assert confidence_level(1.0, 2, checks) == "HIGH"
    assert confidence_level(1.0, 1, checks) == "MEDIUM"
    assert confidence_level(0.8, 2, checks) == "MEDIUM"
    assert confidence_level(0.5, 2, checks) == "LOW"
