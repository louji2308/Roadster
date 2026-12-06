from __future__ import annotations

from pathlib import Path

import pytest
from contracts.models import Candidate, Mode
from roadster.pipeline import engines
from roadster.pipeline.engines import DiscoveredEngine, RunContext, run_engines


class _Good:
    def __init__(self, rule_id: str, claim_id: str) -> None:
        self._rule = rule_id
        self._claim = claim_id

    def run(self, ctx: RunContext) -> list[Candidate]:
        return [
            Candidate(
                rule_id=self._rule,
                family="test",
                claim_ids=[self._claim],
                reason_code="synthetic",
                mode=Mode.SYNTHETIC,
            )
        ]


class _Broken:
    def run(self, ctx: RunContext) -> list[Candidate]:
        raise RuntimeError("boom")


def test_run_engines_collects_sorted_candidates_and_abstains_on_failure() -> None:
    notes: list[str] = []
    ctx = RunContext(claims=())
    engines_under_test = [
        DiscoveredEngine("b", _Good("R-2", "c2"), None),
        DiscoveredEngine("broken", _Broken(), None),
        DiscoveredEngine("a", _Good("R-1", "c1"), None),
    ]
    candidates = run_engines(engines_under_test, ctx, notes)
    assert [item.rule_id for item in candidates] == ["R-1", "R-2"]
    assert notes == ["engines: broken failed (RuntimeError); candidates abstained"]


def test_discovery_does_not_treat_submodule_as_engine() -> None:
    found = engines.discover_engines()
    assert all(callable(getattr(item.engine, "run", None)) for item in found.engines)
    assert any(item.name == "roadster.engines.compliance.engine" for item in found.engines)


def test_discover_engines_reports_absent_package(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(name: str) -> None:
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(engines.importlib, "import_module", missing)
    found = engines.discover_engines()
    assert found.engines == []
    assert found.notes == ["engines: roadster.engines not on main; no engines ran"]


def test_skeptic_source_is_none_when_module_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(engines.importlib.util, "find_spec", lambda name: None)
    assert engines.skeptic_source() is None


def test_skeptic_source_returns_origin_when_file_exists(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    origin = tmp_path / "skeptic.py"
    origin.write_text("", encoding="utf-8")

    class _Spec:
        def __init__(self) -> None:
            self.origin = str(origin)

    monkeypatch.setattr(engines.importlib.util, "find_spec", lambda name: _Spec())
    assert engines.skeptic_source() == origin
