"""Engine and Skeptic discovery: modules are found by scanning, never listed by hand."""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import pkgutil
from collections.abc import Iterable
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

from contracts.models import Candidate, Claim, Mode, Provision

from roadster.match.structure_links import StructureMatches

ENGINES_PACKAGE = "roadster.engines"
SKEPTIC_MODULE = "roadster.skeptic"


@dataclass(frozen=True)
class Abstention:
    """An engine declined to judge some input. It is coverage, not a finding (PLAN D-31)."""

    rule_id: str
    reason: str
    claim_ids: tuple[str, ...] = ()


_ABSTENTIONS: ContextVar[list[Abstention] | None] = ContextVar("abstentions", default=None)


def record_abstention(rule_id: str, reason: str, claim_ids: Iterable[str] = ()) -> None:
    """Keep an abstention in the collector of the running ``run_engines``; a no-op outside one."""

    sink = _ABSTENTIONS.get()
    if sink is not None:
        sink.append(Abstention(rule_id, reason, tuple(claim_ids)))


@dataclass(frozen=True)
class RunContext:
    """Read-only data handed to every engine (C2 RunContext)."""

    claims: tuple[Claim, ...]
    provisions: tuple[Provision, ...] = ()
    project_code: str = ""
    bid_date: date | None = None
    document_types: dict[str, str] = field(default_factory=dict)
    document_lineage: dict[str, str] = field(default_factory=dict)
    mode: Mode = Mode.REAL
    structure_matches: StructureMatches | None = None


@dataclass(frozen=True)
class DiscoveredEngine:
    name: str
    engine: Any
    source: Path | None


@dataclass
class Discovery:
    engines: list[DiscoveredEngine] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _source_of(module: ModuleType) -> Path | None:
    source = inspect.getsourcefile(module)
    return Path(source) if source else None


def discover_engines() -> Discovery:
    """Import every module under ``roadster.engines`` and collect its ``engine`` object."""

    found = Discovery()
    try:
        package = importlib.import_module(ENGINES_PACKAGE)
    except ModuleNotFoundError:
        found.notes.append(f"engines: {ENGINES_PACKAGE} not on main; no engines ran")
        return found

    def _skip(name: str) -> None:
        found.notes.append(f"engines: {name} could not be scanned")

    walker = pkgutil.walk_packages(package.__path__, prefix=f"{ENGINES_PACKAGE}.", onerror=_skip)
    for info in walker:
        try:
            module = importlib.import_module(info.name)
        except Exception:
            found.notes.append(f"engines: {info.name} failed to import; skipped")
            continue
        engine = getattr(module, "engine", None)
        if not callable(getattr(engine, "run", None)):
            engine = None
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if cls.__module__ != module.__name__ or not hasattr(cls, "engine_id"):
                    continue
                try:
                    params = inspect.signature(cls).parameters
                    engine = cls(mode=Mode.REAL) if "mode" in params else cls()
                except Exception as exc:
                    found.notes.append(
                        f"engines: {info.name} initialization failed ({type(exc).__name__})"
                    )
                break
        if engine is None:
            continue
        found.engines.append(DiscoveredEngine(info.name, engine, _source_of(module)))
    found.engines.sort(key=lambda item: item.name)
    return found


def run_engines(
    engines: Iterable[DiscoveredEngine],
    ctx: RunContext,
    notes: list[str],
    abstentions: list[Abstention] | None = None,
) -> list[Candidate]:
    candidates: list[Candidate] = []
    token = _ABSTENTIONS.set(abstentions)
    try:
        for item in engines:
            try:
                produced = list(item.engine.run(ctx))
            except Exception as exc:
                notes.append(
                    f"engines: {item.name} failed ({type(exc).__name__}); candidates abstained"
                )
                continue
            candidates.extend(
                candidate.model_copy(update={"mode": ctx.mode}) for candidate in produced
            )
    finally:
        _ABSTENTIONS.reset(token)
    return sorted(candidates, key=lambda c: (c.rule_id, tuple(c.claim_ids)))


def skeptic_source() -> Path | None:
    """Source file of ``roadster.skeptic`` when it exists on this checkout, else ``None``."""

    spec = importlib.util.find_spec(SKEPTIC_MODULE)
    if spec is None or spec.origin is None or not Path(spec.origin).is_file():
        return None
    return Path(spec.origin)
