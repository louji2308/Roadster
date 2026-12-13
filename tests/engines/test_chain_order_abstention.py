"""A chainage range that runs backwards or has no length is reported as an abstention, never dropped."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest
from contracts.models import Candidate
from roadster.engines.chainage_checks import engine as chainage_checks
from roadster.engines.derivation import engine as derivation
from roadster.ledger.chainage import order_problem
from roadster.pipeline.engines import Abstention, DiscoveredEngine, RunContext, run_engines

from tests.known_answers.builders import claim, ctx


def _run(engine: Any, context: RunContext) -> tuple[list[Candidate], list[Abstention]]:
    abstentions: list[Abstention] = []
    candidates = run_engines([DiscoveredEngine("under-test", engine, None)], context, [], abstentions)
    return candidates, abstentions


def test_order_problem_names_backwards_and_zero_length_ranges() -> None:
    assert order_problem(Decimal(0), Decimal(5000)) is None
    assert "backwards" in (order_problem(Decimal(5000), Decimal(0)) or "")
    assert "zero length" in (order_problem(Decimal(5000), Decimal(5000)) or "")


@pytest.mark.parametrize(("start", "end", "word"), [("5000", "0", "backwards"), ("5000", "5000", "zero length")])
def test_derivation_abstains_on_an_unusable_range(start: str, end: str, word: str) -> None:
    claims = (
        claim("S", "start_m", number=start, entity_type="project_limit", entity="chainage_limits"),
        claim("E", "end_m", number=end, entity_type="project_limit", entity="chainage_limits"),
        claim("L", "length_km", number="4.999", entity_type="stated_length", entity="project_length_km"),
    )
    candidates, abstentions = _run(derivation, ctx(*claims))
    assert candidates == []
    assert [item.rule_id for item in abstentions] == ["DERIVATION"]
    assert word in abstentions[0].reason
    assert abstentions[0].claim_ids == ("S", "E")


def test_a_backwards_declared_span_is_an_abstention_of_chain_order() -> None:
    declared = claim("D", "chainage_limits", text="5+000 to 0+000", entity="PROJECT", entity_type="PROJECT")
    candidates, abstentions = _run(chainage_checks, ctx(declared))
    assert candidates == []
    assert [item.rule_id for item in abstentions] == ["CHAIN-ORDER"]
    assert "backwards" in abstentions[0].reason
    assert abstentions[0].claim_ids == ("D",)


def test_a_forward_declared_span_does_not_abstain() -> None:
    declared = claim("D", "chainage_limits", text="0+000 to 5+000", entity="PROJECT", entity_type="PROJECT")
    _, abstentions = _run(chainage_checks, ctx(declared))
    assert abstentions == []
