"""ARITH-LINE-AMOUNT reads line items only; SUB-TOTAL and CARRIED-FWD rows are never lines."""

from __future__ import annotations

from contracts.models import Claim
from roadster.engines.arithmetic import engine as arithmetic

from tests.engines.conftest import SeedContext
from tests.skeptic.factories import claim

RULE = "ARITH-LINE-AMOUNT"


def _boq_row(entity: str, code: str, quantity: str, rate: str, amount: str) -> list[Claim]:
    code_claim = claim(f"{entity}-code", "0", entity=entity, attribute="boq_item_code", unit=None)
    code_claim = code_claim.model_copy(
        update={"value_decimal": None, "value_text": code, "literal": code}
    )
    return [
        code_claim,
        claim(f"{entity}-qty", quantity, entity=entity, attribute="boq_quantity", unit=None),
        claim(f"{entity}-rate", rate, entity=entity, attribute="boq_rate", unit=None),
        claim(f"{entity}-amount", amount, entity=entity, attribute="boq_amount", unit=None),
    ]


def _line_candidates(claims: list[Claim]) -> list:
    context = SeedContext(claims=tuple(claims))
    return [candidate for candidate in arithmetic.run(context) if candidate.rule_id == RULE]


def test_subtotal_and_carried_forward_rows_are_not_line_items() -> None:
    claims = _boq_row("BOQ#r7", "SUB-TOTAL", "0", "0", "33277468.75") + _boq_row(
        "BOQ#r8", "CARRIED-FWD", "0", "0", "33277468.75"
    )
    assert _line_candidates(claims) == []


def test_line_item_error_puts_the_stated_amount_first() -> None:
    claims = _boq_row("BOQ#r4", "RCC-M30", "486", "8950", "4394700")
    [candidate] = _line_candidates(claims)
    by_id = {item.id: item for item in claims}
    assert by_id[candidate.claim_ids[0]].attribute == "boq_amount"
    assert {by_id[cid].attribute for cid in candidate.claim_ids} == {
        "boq_amount",
        "boq_quantity",
        "boq_rate",
    }


def test_correct_line_item_is_silent() -> None:
    claims = _boq_row("BOQ#r4", "RCC-M30", "486", "8950", "4349700")
    assert _line_candidates(claims) == []
