"""A candidate takes the mode of the run that produced it, whatever the engine set."""

from __future__ import annotations

from contracts.models import Mode
from roadster.pipeline.engines import DiscoveredEngine, RunContext, run_engines
from tests.skeptic.factories import candidate


class _MislabelledEngine:
    def run(self, ctx: RunContext):
        return [candidate("c1", "c2").model_copy(update={"mode": Mode.SYNTHETIC})]


def test_candidates_take_the_run_mode() -> None:
    ctx = RunContext(claims=(), mode=Mode.REAL)
    notes: list[str] = []
    produced = run_engines([DiscoveredEngine("mislabelled", _MislabelledEngine(), None)], ctx, notes)
    assert [item.mode for item in produced] == [Mode.REAL]
    assert notes == []


def test_default_run_context_is_real() -> None:
    assert RunContext(claims=()).mode == Mode.REAL