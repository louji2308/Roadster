"""One test per row of the contract precedence table (docs/Idea.md section 6.2)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from contracts.models import Basis, Claim, Mode, Provision
from roadster.engines.arithmetic import Arithmetic
from roadster.engines.precedence import (
    RULE_AMBIGUOUS,
    PrecedenceEngine,
    governing_schedule,
    load_precedence,
)

from tests.skeptic.factories import anchor, claim


@dataclass
class _Ctx:
    claims: tuple[Claim, ...]
    document_types: dict[str, str] = field(default_factory=dict)
    mode: Mode = Mode.REAL
    provisions: tuple[Provision, ...] = ()
    project_code: str = ""
    bid_date: date | None = None


def _entity(value: Claim, entity_type: str) -> Claim:
    return value.model_copy(update={"entity_type": entity_type})


def _project_pair(first_doc: str, second_doc: str) -> tuple[Claim, Claim]:
    first = claim("p1", "10.00", doc_id=first_doc, entity="SYN-PROJ-001", attribute="scope_km")
    second = claim("p2", "12.00", doc_id=second_doc, entity="SYN-PROJ-001", attribute="scope_km")
    return _entity(first, "PROJECT"), _entity(second, "PROJECT")


def test_row_schedules_over_annexes_issue_schedule_governs() -> None:
    first, second = _project_pair("SYN-DOC-B", "SYN-DOC-ANNEX")
    types = {"SYN-DOC-B": "SCHEDULE_B", "SYN-DOC-ANNEX": "OTHER"}
    assert governing_schedule(first, second, types, load_precedence()) == "SCHEDULE_B"
    assert PrecedenceEngine().run(_Ctx((first, second), types)) == []


def test_row_two_sources_without_a_governing_schedule_are_precedence_ambiguous() -> None:
    first, second = _project_pair("SYN-DOC-R", "SYN-DOC-ANNEX")
    types = {"SYN-DOC-R": "REPORT", "SYN-DOC-ANNEX": "OTHER"}
    [candidate] = PrecedenceEngine().run(_Ctx((first, second), types))
    assert candidate.rule_id == RULE_AMBIGUOUS
    assert "PRECEDENCE AMBIGUOUS" in candidate.reason_code
    assert candidate.claim_ids == ["p1", "p2"]


def test_row_one_source_with_no_contractual_precedence_is_reported_as_such() -> None:
    """Neither claim concerns an issue the agreement orders: no source can govern it."""

    first = _entity(
        claim("n1", "10.00", doc_id="SYN-DOC-A", entity="SYN-X", attribute="note_value"),
        "asset",
    )
    second = _entity(
        claim("n2", "12.00", doc_id="SYN-DOC-B", entity="SYN-X", attribute="note_value"),
        "asset",
    )

    [candidate] = PrecedenceEngine().run(_Ctx((first, second), {}))

    assert candidate.reason_code == "PRECEDENCE AMBIGUOUS: NO SINGLE GOVERNING SOURCE"
    assert candidate.claim_ids == ["n1", "n2"]


def test_row_two_documents_of_the_same_governing_type_are_ambiguous() -> None:
    first = claim("a1", "10.00", doc_id="SYN-DOC-A", entity="SYN-DEV", attribute="speed")
    second = claim("a2", "12.00", doc_id="SYN-DOC-B", entity="SYN-DEV", attribute="speed")
    types = {"SYN-DOC-A": "SCHEDULE_B", "SYN-DOC-B": "SCHEDULE_B"}

    [candidate] = PrecedenceEngine().run(
        _Ctx((_entity(first, "PROJECT"), _entity(second, "PROJECT")), types)
    )

    assert candidate.reason_code == ("PRECEDENCE AMBIGUOUS: two documents of type SCHEDULE_B")


def test_row_a_missing_governing_schedule_is_named() -> None:
    first = _entity(
        claim("m1", "10.00", doc_id="SYN-DOC-A", entity="SYN-FAC", attribute="facility_area"),
        "FACILITY",
    )
    second = _entity(
        claim("m2", "12.00", doc_id="SYN-DOC-B", entity="SYN-FAC", attribute="facility_area"),
        "FACILITY",
    )

    [candidate] = PrecedenceEngine().run(
        _Ctx((first, second), {"SYN-DOC-A": "OTHER", "SYN-DOC-B": "OTHER"})
    )

    assert candidate.reason_code == (
        "PRECEDENCE AMBIGUOUS: governing source missing, no document of type SCHEDULE_C"
    )


def test_row_specifications_over_drawing_note_schedule_d_governs() -> None:
    drawing = _entity(
        claim("d1", "80.00", doc_id="SYN-DOC-DRAW", entity="SYN-DEV-001", attribute="speed"),
        "DEVIATION",
    )
    schedule = _entity(
        claim("d2", "100.00", doc_id="SYN-DOC-D", entity="SYN-DEV-001", attribute="speed"),
        "DEVIATION",
    )
    types = {"SYN-DOC-DRAW": "DRAWING", "SYN-DOC-D": "SCHEDULE_D"}
    assert governing_schedule(drawing, schedule, types, load_precedence()) == "SCHEDULE_D"
    assert PrecedenceEngine().run(_Ctx((drawing, schedule), types)) == []


def test_row_words_prevail_over_numerals_on_an_amount_mismatch() -> None:
    words = Claim(
        id="w1",
        entity_type="asset",
        entity_key="SYN-COST-001",
        attribute="cost_in_words",
        literal="twelve thousand three hundred forty five rupees only",
        value_text="twelve thousand three hundred forty five rupees only",
        basis=Basis.EXISTING,
        anchor=anchor(),
    )
    matching = claim("f1", "12345.00", entity="SYN-COST-001", attribute="cost_in_figures")
    mismatched = claim("f2", "12346.00", entity="SYN-COST-001", attribute="cost_in_figures")
    assert Arithmetic().run(_Ctx((words, matching))) == []
    [candidate] = Arithmetic().run(_Ctx((words, mismatched)))
    assert candidate.rule_id == "NUM-WORDS"
    assert candidate.claim_ids == ["w1", "f2"]


def test_row_arithmetic_recomputes_at_two_dp_round_half_up() -> None:
    quantity = claim("q", "3.00", entity="SYN-BOQ-001", attribute="boq_quantity", unit=None)
    rate = claim("r", "4.135", entity="SYN-BOQ-001", attribute="boq_rate", unit=None)
    exact = claim("m1", "12.41", entity="SYN-BOQ-001", attribute="boq_amount", unit=None)
    short = claim("m2", "12.40", entity="SYN-BOQ-001", attribute="boq_amount", unit=None)
    assert Decimal("3.00") * Decimal("4.135") == Decimal("12.405")
    assert Arithmetic().run(_Ctx((quantity, rate, exact))) == []
    [candidate] = Arithmetic().run(_Ctx((quantity, rate, short)))
    assert candidate.rule_id == "ARITH-TOTAL"


def test_precedence_registry_declares_dpr_stage_prediction() -> None:
    assert load_precedence().prediction_at_dpr_stage is True
