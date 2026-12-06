"""L2A engines on the synthetic seed-0 manifest: expected candidate counts and hard negatives."""

from __future__ import annotations

from contracts.models import Verdict
from roadster.engines.arithmetic import engine as arithmetic
from roadster.engines.boq import engine as boq
from roadster.engines.chainage_checks import engine as chainage_checks
from roadster.engines.consistency import engine as consistency
from roadster.engines.precedence import engine as precedence
from roadster.ml.calibrate import Calibrator
from roadster.skeptic import run as skeptic_run

from tests.engines.conftest import SeedContext, rule_counts


def _all(seed0: SeedContext) -> list:
    engines = (chainage_checks, arithmetic, boq, consistency, precedence)
    return [candidate for engine in engines for candidate in engine.run(seed0)]


def test_chainage_checks_counts(seed0: SeedContext) -> None:
    counts = rule_counts(chainage_checks.run(seed0))
    assert counts == {
        "CHAIN-NON-MONOTONIC": 1,  # REPORT lists BR-03 (8+600) above CD-11 (7+200)
        "CHAIN-OUTSIDE-LIMITS": 2,  # FLY-01 12+900 in SCHEDULE_B and in REPORT
        "CHAIN-SPAN-GAP": 1,  # TCS-02 ends 4+500, TCS-03 starts 5+000
        "CHAIN-SPAN-OVERLAP": 1,  # TCS-03 ends 7+500, TCS-04 starts 7+000
    }


def test_arithmetic_counts(seed0: SeedContext) -> None:
    counts = rule_counts(arithmetic.run(seed0))
    assert counts == {
        "ARITH-DERIVED-LENGTH": 1,  # REPORT length 12.500 km vs limits 12.000 km
        "ARITH-LINE-AMOUNT": 1,  # RCC-M30 #1 amount != quantity x rate
        "ARITH-SUBTOTAL": 1,  # SUB-TOTAL 100.00 above the sum of its components
        "ARITH-WORDS-FIGURES": 1,  # cost in words != cost in figures
    }


def test_boq_counts(seed0: SeedContext) -> None:
    assert rule_counts(boq.run(seed0)) == {"BOQ-DUPLICATE": 1, "BOQ-UNIT": 1, "BOQ-QTY-AREA": 1}


def test_consistency_counts(seed0: SeedContext) -> None:
    counts = rule_counts(consistency.run(seed0))
    assert counts == {
        "CONS-ATTRIBUTE-DRIFT": 3,  # project identity, span arrangement, carriageway width
        "CONS-BASIS-MIXING": 1,  # EXISTING BR-02 chainage located in the design report
        "CONS-CHAINAGE-MISMATCH": 3,  # BR-02 across SCHEDULE_B, REPORT and KMZ
        "CONS-COUNT-MISMATCH": 1,  # REPORT summary 24 vs 25
        "CONS-EDITION-MISMATCH": 1,  # IRC:112 cited as 2011 and 2020
        "CONS-STRUCTURE-ABSENT": 2,  # CD-04 missing from REPORT, BR-07 extra in REPORT
        "CONS-TRANSPOSITION": 2,  # BR-03 digits transposed in REPORT
    }


def test_precedence_counts(seed0: SeedContext) -> None:
    assert rule_counts(precedence.run(seed0)) == {"PREC-AMBIGUOUS": 2}


def test_precedence_is_ambiguous_without_document_types(seed0: SeedContext) -> None:
    bare = SeedContext(claims=seed0.claims)
    assert len(precedence.run(bare)) > len(precedence.run(seed0))


def _entity_keys(seed0: SeedContext, candidate) -> set[str]:  # type: ignore[no-untyped-def]
    by_id = {claim.id: claim for claim in seed0.claims}
    return {by_id[claim_id].entity_key for claim_id in candidate.claim_ids}


def test_hard_negative_h01_existing_vs_design_chainage_is_silent(seed0: SeedContext) -> None:
    # EXISTING 2+500 and DESIGN 2+550 differ by the Annex-I station equation.
    assert all("BR-01" not in _entity_keys(seed0, c) for c in _all(seed0))


def test_hard_negative_h02_clause_1_3_rounding_is_silent(seed0: SeedContext) -> None:
    # 12000.004 m and 12000.000 m are equal at 2 dp.
    assert all("TOTAL" not in _entity_keys(seed0, c) for c in _all(seed0))


def test_hard_negative_h03_subtotal_is_not_a_duplicate(seed0: SeedContext) -> None:
    flagged = [c for c in boq.run(seed0) if c.rule_id == "BOQ-DUPLICATE"]
    assert all("SUB-TOTAL" not in _entity_keys(seed0, c) for c in flagged)
    assert all("CARRIED-FWD" not in _entity_keys(seed0, c) for c in flagged)


def test_hard_negative_h04_deck_vs_carriageway_is_silent(seed0: SeedContext) -> None:
    by_id = {claim.id: claim for claim in seed0.claims}
    for candidate in _all(seed0):
        attributes = {by_id[claim_id].attribute for claim_id in candidate.claim_ids}
        assert "deck_width" not in attributes


def test_hard_negative_h05_edition_in_force_at_bid_date_is_silent(seed0: SeedContext) -> None:
    # DEV-01 cites a different standard (IRC:SP:73); it must not be paired with the report.
    assert all("DEV-01" not in _entity_keys(seed0, c) for c in _all(seed0))


def test_every_candidate_is_synthetic_and_has_claims(seed0: SeedContext) -> None:
    for candidate in _all(seed0):
        assert candidate.claim_ids
        assert candidate.mode.value == "SYNTHETIC"


def _reading(value) -> tuple[object, str | None]:  # type: ignore[no-untyped-def]
    key = value.normalized_decimal if value.normalized_decimal is not None else value.literal
    return (key if not isinstance(key, str) else key.strip().lower(), value.unit)


def test_no_finding_pairs_a_claim_with_itself_or_a_conflict_with_identical_readings(
    seed0: SeedContext,
) -> None:
    findings = skeptic_run(_all(seed0), seed0.claims, calibrator=Calibrator())
    assert findings
    for finding in findings:
        assert len({value.claim_id for value in finding.values}) == 2, finding.rule_id
        if finding.verdict is Verdict.CONFLICT:
            assert len({_reading(value) for value in finding.values}) == 2, finding.rule_id
