"""The seed controls defect placement and values; seed 0 stays frozen.

These are regression guards for the honest-evaluation fix: before it, every seed produced the
same defect placement and the same findings, so the scoreboard measured one test case.
"""

from __future__ import annotations

from pathlib import Path

from roadster import REPO_ROOT
from roadster.synth.defects import instances_for
from roadster.synth.model import build_truth
from roadster.synth.package import build_package
from roadster.synth.plan import CANONICAL

#: The held-out seeds used by ``tools/evaluate_seeds.py`` (split_for_seed -> "holdout").
HELD_OUT_SEEDS = tuple(range(2001, 2011))


def _placement(seed: int) -> tuple[str, ...]:
    plan = build_truth(seed).plan
    return (
        plan.outlier_key,
        plan.transpose_key,
        plan.basis_key,
        plan.width_key,
        plan.span_key,
        plan.missing_key,
        plan.extra_key,
        plan.marker_key,
        str(plan.transposed_chainage_m),
        str(plan.drifted_carriageway_m),
        plan.drifted_span,
        plan.report_length_km,
        str(plan.cost_figures),
        str(plan.boq_area_quantity),
    )


def test_seed_zero_is_the_frozen_demo_plan() -> None:
    assert build_truth(0).plan == CANONICAL


def test_held_out_seeds_have_distinct_placements() -> None:
    placements = [_placement(seed) for seed in HELD_OUT_SEEDS]
    assert len(set(placements)) == len(placements)


def test_two_seeds_move_the_same_defect_to_different_entities_and_values() -> None:
    first = build_truth(2001).plan
    second = build_truth(2002).plan
    assert (first.outlier_key, first.transpose_key, first.missing_key) != (
        second.outlier_key,
        second.transpose_key,
        second.missing_key,
    )
    assert (first.transposed_chainage_m, first.report_length_km) != (
        second.transposed_chainage_m,
        second.report_length_km,
    )


def test_defect_notes_follow_the_plan() -> None:
    plan = build_truth(2001).plan
    notes = {instance.id: instance.note for instance in instances_for(plan)}
    assert plan.outlier_key in notes["D04-01"]
    assert f"{int(plan.transposed_chainage_m)}" in notes["D03-01"].replace("+", "")
    assert plan.report_length_km in notes["D20-01"]


def test_seed_zero_reproduces_the_committed_fixture(tmp_path: Path) -> None:
    built = build_package(0, tmp_path / "seed-0")
    fixture = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"
    assert (built.root / "manifest.json").read_bytes() == fixture.read_bytes()
