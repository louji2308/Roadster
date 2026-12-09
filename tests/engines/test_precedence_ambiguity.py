"""Precedence ambiguity: a governing-schedule conflict is reported, never silently resolved (AGENTS 2.2)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from contracts.models import Claim, Mode, Provision
from roadster.engines.precedence import (
    RULE_AMBIGUOUS,
    PrecedenceEngine,
    governing_schedule,
    load_precedence,
)

from tests.skeptic.factories import claim


@dataclass
class _Ctx:
    claims: tuple[Claim, ...]
    document_types: dict[str, str] = field(default_factory=dict)
    mode: Mode = Mode.REAL
    provisions: tuple[Provision, ...] = ()
    project_code: str = ""
    bid_date: date | None = None


def _project(claim_id: str, value: str, doc_id: str) -> Claim:
    built = claim(claim_id, value, doc_id=doc_id, entity="SYN-PROJ-001", attribute="scope_km")
    return built.model_copy(update={"entity_type": "PROJECT"})


def test_one_governing_schedule_document_has_no_ambiguity_candidate() -> None:
    first = _project("p1", "10.00", "SYN-DOC-B")
    second = _project("p2", "12.00", "SYN-DOC-ANNEX")
    types = {"SYN-DOC-B": "SCHEDULE_B", "SYN-DOC-ANNEX": "OTHER"}
    assert governing_schedule(first, second, types, load_precedence()) == "SCHEDULE_B"
    assert PrecedenceEngine().run(_Ctx((first, second), types)) == []


def test_two_documents_of_the_governing_type_are_reported_not_resolved() -> None:
    first = _project("p1", "10.00", "SYN-DOC-B1")
    second = _project("p2", "12.00", "SYN-DOC-B2")
    types = {"SYN-DOC-B1": "SCHEDULE_B", "SYN-DOC-B2": "SCHEDULE_B"}
    assert governing_schedule(first, second, types, load_precedence()) is None
    [candidate] = PrecedenceEngine().run(_Ctx((first, second), types))
    assert candidate.rule_id == RULE_AMBIGUOUS
    assert candidate.family == RULE_AMBIGUOUS
    assert candidate.claim_ids == ["p1", "p2"]
    assert candidate.reason_code == "PRECEDENCE AMBIGUOUS: two documents of type SCHEDULE_B"
    assert candidate.mode is Mode.REAL


def test_no_governing_schedule_document_is_reported_as_governing_source_missing() -> None:
    first = _project("p1", "10.00", "SYN-DOC-R")
    second = _project("p2", "12.00", "SYN-DOC-ANNEX")
    types = {"SYN-DOC-R": "REPORT", "SYN-DOC-ANNEX": "OTHER"}
    assert governing_schedule(first, second, types, load_precedence()) is None
    [candidate] = PrecedenceEngine().run(_Ctx((first, second), types))
    assert candidate.rule_id == RULE_AMBIGUOUS
    assert candidate.claim_ids == ["p1", "p2"]
    assert candidate.reason_code == (
        "PRECEDENCE AMBIGUOUS: governing source missing, no document of type SCHEDULE_B"
    )
