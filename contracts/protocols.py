"""C2 structural interfaces shared by Roadster modules."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from typing import Protocol

from contracts.models import (
    Candidate,
    Claim,
    CoverageRecord,
    Finding,
    Mode,
    Provision,
)


class DocumentInput(Protocol):
    id: str
    type: str
    revision: str
    sha256: str


class RunContext(Protocol):
    """Read-only data provided to rule engines."""

    @property
    def claims(self) -> tuple[Claim, ...]: ...
    @property
    def provisions(self) -> tuple[Provision, ...]: ...
    @property
    def project_code(self) -> str: ...
    @property
    def bid_date(self) -> date | None: ...
    @property
    def mode(self) -> Mode: ...


class Extractor(Protocol):
    def extract(self, doc: DocumentInput) -> Iterator[Claim]: ...

    def coverage(self) -> list[CoverageRecord]: ...


class Engine(Protocol):
    def run(self, ctx: RunContext) -> list[Candidate]: ...


class Skeptic(Protocol):
    def challenge(self, candidate: Candidate, ctx: RunContext) -> Finding: ...


class Scribe(Protocol):
    def render(self, finding: Finding) -> str: ...


class Resolution(Protocol):
    winner: Provision | None
    candidates: tuple[Provision, ...]
    authority_conflict: bool
    reasons: tuple[str, ...]


class Registry(Protocol):
    def resolve(self, scope: dict[str, object], on_date: date) -> Resolution: ...


def register_extractor(cls: type[Extractor]) -> type[Extractor]:
    """Decorator target; implementations are discovered by module scanning."""
    cls.__roadster_extractor__ = True  # type: ignore[attr-defined]  # read by module discovery; undeclared on the Protocol
    return cls


def register_engine(engine_id: str, families: tuple[str, ...]):
    """Decorator target; the engine registry is data-driven and auto-discovered."""

    def decorate(cls: type[Engine]) -> type[Engine]:
        cls.engine_id = engine_id  # type: ignore[attr-defined]  # read by engine discovery; undeclared on the Protocol
        cls.families = families  # type: ignore[attr-defined]  # read by engine discovery; undeclared on the Protocol
        return cls

    return decorate
