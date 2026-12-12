"""P1-34: the arithmetic, unit and cost-word coverage lost on 8 Dec, rebuilt as known answers.

Every input is built here; no document is read.
"""

from decimal import Decimal

from contracts.models import Basis, Claim, Mode

from roadster.engines.arithmetic import Arithmetic, q2, words_to_amount
from roadster.engines.boq import Boq
from roadster.pipeline.engines import RunContext

from tests.known_answers.builders import claim, ctx


def _amount(number: str, code: str = "1", doc: str = "SYN-DOC-A") -> Claim:
    return claim(
        code,
        "boq_amount",
        number=number,
        entity=f"SYN-BOQ-{code}",
        doc=doc,
        basis=Basis.DESIGN,
    )


def _quantity(number: str, code: str = "1", doc: str = "SYN-DOC-A") -> Claim:
    return claim(
        code, "boq_quantity", number=number, entity=f"SYN-BOQ-{code}", doc=doc
    )


def _rate(number: str, code: str = "1", doc: str = "SYN-DOC-A") -> Claim:
    return claim(code, "boq_rate", number=number, entity=f"SYN-BOQ-{code}", doc=doc)


def _run(engine, *claims: Claim) -> list:
    return engine.run(ctx(*claims))


def test_amount_equal_to_quantity_times_rate_is_silent() -> None:
    assert _run(Arithmetic(), _quantity("3.00"), _rate("4.135"), _amount("12.41")) == []


def test_amount_short_by_one_paisa_is_a_total_finding() -> None:
    [candidate] = _run(Arithmetic(), _quantity("3.00"), _rate("4.135"), _amount("12.40"))
    assert candidate.rule_id == "ARITH-TOTAL"
    assert "2 DP, ROUND_HALF_UP" in candidate.reason_code


def test_half_a_paisa_rounds_up_not_to_even() -> None:
    assert q2(Decimal("12.405")) == Decimal("12.41")
    assert q2(Decimal("12.415")) == Decimal("12.42")


def test_an_amount_in_words_matches_an_indian_system_figure() -> None:
    assert words_to_amount("twelve lakh thirty four thousand five hundred sixty seven") == (
        Decimal("1234567")
    )
    assert words_to_amount("one crore two lakh") == Decimal("10200000")


def test_an_unknown_word_in_the_written_amount_abstains() -> None:
    assert words_to_amount("twelve thousand and some") is None


def test_the_written_amount_and_the_figure_are_compared_at_two_places() -> None:
    words = Claim(
        id="W",
        entity_type="COST",
        entity_key="SYN-COST-1",
        attribute="cost_in_words",
        literal="twelve thousand three hundred forty five rupees only",
        value_text="twelve thousand three hundred forty five rupees only",
        basis=Basis.DESIGN,
        anchor=claim("anchor", "cost_in_figures", number="0").anchor,
    )
    matching = claim("F-OK", "cost_in_figures", number="12345", entity="SYN-COST-1")
    differing = claim("F-BAD", "cost_in_figures", number="12346", entity="SYN-COST-1")

    assert _run(Arithmetic(), words, matching) == []
    [candidate] = _run(Arithmetic(), words, differing)
    assert candidate.rule_id == "NUM-WORDS"


def test_one_item_code_billed_in_two_units_is_a_unit_finding() -> None:
    first_code = claim("C1", "boq_item_code", text="2.01", entity="SYN-BOQ-1")
    first_unit = claim("U1", "boq_unit", text="cum", entity="SYN-BOQ-1")
    second_code = claim("C2", "boq_item_code", text="2.01", entity="SYN-BOQ-2")
    second_unit = claim("U2", "boq_unit", text="sqm", entity="SYN-BOQ-2")

    candidates = _run(Boq(), first_code, first_unit, second_code, second_unit)

    assert [item.rule_id for item in candidates] == ["BOQ-UNIT"]


def test_one_item_code_in_one_unit_is_silent() -> None:
    first_code = claim("C1", "boq_item_code", text="2.01", entity="SYN-BOQ-1")
    first_unit = claim("U1", "boq_unit", text="cum", entity="SYN-BOQ-1")
    second_code = claim("C2", "boq_item_code", text="2.01", entity="SYN-BOQ-2")
    second_unit = claim("U2", "boq_unit", text="cum", entity="SYN-BOQ-2")

    assert _run(Boq(), first_code, first_unit, second_code, second_unit) == []


def test_the_same_quantity_and_rate_billed_twice_is_a_duplicate() -> None:
    code_a = claim("DA", "boq_item_code", text="2.01", entity="SYN-BOQ-1")
    qty_a = claim("QA", "boq_quantity", number="10", entity="SYN-BOQ-1")
    rate_a = claim("RA", "boq_rate", number="100", entity="SYN-BOQ-1")
    code_b = claim("DB", "boq_item_code", text="2.01", entity="SYN-BOQ-2")
    qty_b = claim("QB", "boq_quantity", number="10", entity="SYN-BOQ-2")
    rate_b = claim("RB", "boq_rate", number="100", entity="SYN-BOQ-2")

    candidates = _run(Boq(), code_a, qty_a, rate_a, code_b, qty_b, rate_b)

    assert [item.rule_id for item in candidates] == ["BOQ-DUP"]


def test_a_run_context_without_arithmetic_rows_emits_nothing() -> None:
    assert Arithmetic().run(RunContext(claims=(), mode=Mode.REAL)) == []
