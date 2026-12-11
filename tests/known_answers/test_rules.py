"""Known answers per rule ID: the owning engine fires on a tiny defective input and stays silent
once the defect is removed. Inputs are built in code; identifiers are fictional placeholders.

Each case builds the same input twice: ``bad=True`` carries the defect, ``bad=False`` is the
corrected version. The rule must fire on the first and must not fire on the second.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

import pytest
from contracts.models import Basis, Candidate, SheetLocation
from roadster.engines.arithmetic import engine as arithmetic
from roadster.engines.boq import engine as boq
from roadster.engines.chainage_checks import engine as chainage_checks
from roadster.engines.consistency import engine as consistency
from roadster.engines.derivation import engine as derivation
from roadster.engines.identity import engine as identity
from roadster.engines.interval import engine as interval
from roadster.engines.kmz import engine as kmz
from roadster.engines.precedence import engine as precedence
from roadster.engines.workbook import engine as workbook
from roadster.pipeline.engines import RunContext

from tests.known_answers.builders import (
    SYN_BOQ,
    SYN_DOC_A,
    SYN_DOC_B,
    SYN_DOC_C,
    boq_line,
    claim,
    ctx,
    row_location,
    shoulder_engine,
    shoulder_provision,
)


@dataclass(frozen=True)
class RuleCase:
    rule_id: str
    engine: Any
    build: Callable[[bool], RunContext]


def _arith_total(bad: bool) -> RunContext:
    amount = "6.50" if bad else "6.00"
    return ctx(*boq_line("ROW-1", code="ITEM-1", quantity="2.000", rate="3.000", amount=amount))


def _num_words(bad: bool) -> RunContext:
    figure = "12000.00" if bad else "12500.00"
    return ctx(
        claim(
            "COST-WORDS",
            "cost_in_words",
            text="Twelve thousand five hundred only",
            entity="SYN-COST-TOTAL",
            entity_type="cost",
        ),
        claim(
            "COST-FIGURES",
            "cost_in_figures",
            number=figure,
            entity="SYN-COST-TOTAL",
            entity_type="cost",
        ),
    )


def _chain_order(bad: bool) -> RunContext:
    upper, lower = ("1100", "1000") if bad else ("1000", "1100")
    return ctx(
        claim(
            "STR-1",
            "chainage",
            number=upper,
            chainage=upper,
            entity_type="STRUCTURE",
            entity="BR-EXAMPLE-01",
            location=row_location(700.0),
        ),
        claim(
            "STR-2",
            "chainage",
            number=lower,
            chainage=lower,
            entity_type="STRUCTURE",
            entity="BR-EXAMPLE-02",
            location=row_location(600.0),
        ),
    )


def _chain_limit(bad: bool) -> RunContext:
    chainage = "5000" if bad else "2000"
    return ctx(
        claim(
            "LIM-1",
            "chainage_limits",
            text="1+000 to 3+000",
            entity="SYN-PROJECT",
            entity_type="PROJECT",
        ),
        claim(
            "STR-1",
            "chainage",
            number=chainage,
            chainage=chainage,
            entity_type="STRUCTURE",
            entity="BR-EXAMPLE-01",
        ),
    )


def _count_mismatch(bad: bool) -> RunContext:
    third = "4" if bad else "5"
    return ctx(
        claim("CNT-A", "structure_count", number="5", entity="SYN-SECTION-1", doc=SYN_DOC_A),
        claim("CNT-B", "structure_count", number="5", entity="SYN-SECTION-1", doc=SYN_DOC_B),
        claim("CNT-C", "structure_count", number=third, entity="SYN-SECTION-1", doc=SYN_DOC_C),
    )


def _attr_drift(bad: bool) -> RunContext:
    other = "7.00" if bad else "7.50"
    return ctx(
        claim("W-A", "width", number="7.50", entity="SYN-SECTION-1", doc=SYN_DOC_A),
        claim("W-B", "width", number=other, entity="SYN-SECTION-1", doc=SYN_DOC_B),
    )


def _basis_mix(bad: bool) -> RunContext:
    # Equal chainage across bases is the defect; differing chainage across bases is legitimate.
    design = "1000" if bad else "1050"
    return ctx(
        claim(
            "CH-EX",
            "chainage",
            number="1000",
            chainage="1000",
            entity_type="STRUCTURE",
            entity="BR-EXAMPLE-01",
            doc=SYN_DOC_A,
            basis=Basis.EXISTING,
        ),
        claim(
            "CH-DS",
            "chainage",
            number=design,
            chainage=design,
            entity_type="STRUCTURE",
            entity="BR-EXAMPLE-01",
            doc=SYN_DOC_B,
            basis=Basis.DESIGN,
        ),
    )


_EDITION_2015 = shoulder_provision("SYN-IRC-2015", threshold="1.50", issue=date(2015, 1, 1), citation="IRC:SP:73-2015 clause 1")
_EDITION_2018 = shoulder_provision("SYN-IRC-2018", threshold="2.50", issue=date(2018, 1, 1), citation="IRC:SP:73-2018 clause 1")


def _edition_cite(bad: bool) -> RunContext:
    second = "IRC:SP:73-2015" if bad else "IRC:SP:73-2018"
    return ctx(
        claim(
            "ED-A",
            "edition_citation",
            text="IRC:SP:73-2018",
            entity="SYN-SPEC-1",
            entity_type="spec",
            doc=SYN_DOC_A,
        ),
        claim(
            "ED-B",
            "edition_citation",
            text=second,
            entity="SYN-SPEC-1",
            entity_type="spec",
            doc=SYN_DOC_B,
        ),
        provisions=(_EDITION_2015, _EDITION_2018),
        bid_date=date(2020, 1, 1),
    )


_GENERAL_2015 = shoulder_provision("SYN-PROV-GENERAL-2015", threshold="1.50")


def _code_limit(bad: bool) -> RunContext:
    width = "1.20" if bad else "1.80"
    return ctx(
        claim(
            "SEC-W", "shoulder_width_m", number=width, entity="SYN-SECTION-1", entity_type="section"
        ),
        provisions=(_GENERAL_2015,),
        bid_date=date(2020, 1, 1),
    )


def _boq_dup(bad: bool) -> RunContext:
    second = "10.00" if bad else "12.00"
    return ctx(
        *boq_line("ROW-1", code="ITEM-1", unit="SQM", quantity="10.00", rate="5.00"),
        *boq_line("ROW-2", code="ITEM-1", unit="SQM", quantity=second, rate="5.00"),
    )


def _boq_unit(bad: bool) -> RunContext:
    unit = "CUM" if bad else "SQM"
    return ctx(
        *boq_line("ROW-1", code="ITEM-2", unit="SQM", quantity="10.00", rate="5.00"),
        *boq_line("ROW-2", code="ITEM-2", unit=unit, quantity="12.00", rate="5.00"),
    )


def _boq_qty_length(bad: bool) -> RunContext:
    quantity = "35.01" if bad else "35.00"
    return ctx(
        *boq_line(
            "ROW-1",
            code="ITEM-3",
            unit="SQM",
            quantity=quantity,
            rate="1.00",
            length="10.00",
            width="3.50",
        )
    )


def _identity(bad: bool) -> RunContext:
    report = "PRJ-EXAMPLE-02" if bad else "PRJ-EXAMPLE-01"
    return ctx(
        claim(
            "ID-SCHED",
            "project_code",
            text="PRJ-EXAMPLE-01",
            entity="SCHEDULE_A",
            entity_type="project_identity",
            doc=SYN_DOC_A,
        ),
        claim(
            "ID-REPORT",
            "project_code",
            text=report,
            entity="REPORT-1",
            entity_type="project_identity",
            doc=SYN_DOC_B,
        ),
    )


def _workbook_error(bad: bool) -> RunContext:
    where = SheetLocation(sheet="COST", cell="F9")
    if bad:
        cell = claim(
            "WB-F9",
            "error",
            text="#REF!",
            entity="COST!F9",
            entity_type="workbook_cell",
            doc=SYN_BOQ,
            location=where,
        )
    else:
        cell = claim(
            "WB-F9",
            "value",
            number="5.00",
            entity="COST!F9",
            entity_type="workbook_cell",
            doc=SYN_BOQ,
            location=where,
        )
    return ctx(cell)


def _interval_gap(bad: bool) -> RunContext:
    second_start = "1600" if bad else "1500.00"
    rows = (("TCS-ROW-1", "1000", "1500"), ("TCS-ROW-2", second_start, "2000"))
    claims = []
    for key, start, end in rows:
        for attribute, number in (("chainage_from", start), ("chainage_to", end)):
            claims.append(
                claim(
                    f"{key}-{attribute}",
                    attribute,
                    number=number,
                    chainage=number,
                    entity=key,
                    entity_type="tcs_interval",
                    doc="SYN-DOC-TCS",
                )
            )
    return ctx(*claims)


def _kmz_spacing(bad: bool) -> RunContext:
    # Markers every 1000 m on the chainage; the last sits 50 m beyond its place when bad.
    last_lat = "28.027429" if bad else "28.026979"
    lats = ("28.000000", "28.008993", "28.017986", last_lat)
    claims = []
    chainages = ("0", "1000", "2000", "3000")
    for index, (chainage, lat) in enumerate(zip(chainages, lats, strict=True), 1):
        key = f"BR-EXAMPLE-0{index}"
        claims.append(
            claim(
                f"SCH-{index}",
                "chainage",
                number=chainage,
                entity=key,
                entity_type="structure_chainage",
                doc=SYN_DOC_A,
            )
        )
        claims.append(
            claim(
                f"PM-{index}",
                "coordinates",
                text=f"77.000000,{lat}",
                entity=key,
                entity_type="kmz_placemark",
                doc="SYN-DOC-KMZ",
            )
        )
    return ctx(*claims)


def _derivation(bad: bool) -> RunContext:
    stated = "4.500" if bad else "5.000"
    return ctx(
        claim(
            "LIM-START",
            "start_m",
            number="1000",
            entity="SYN-LIMITS",
            entity_type="project_limit",
            doc=SYN_DOC_A,
        ),
        claim(
            "LIM-END",
            "end_m",
            number="6000",
            entity="SYN-LIMITS",
            entity_type="project_limit",
            doc=SYN_DOC_A,
        ),
        claim(
            "LEN-KM",
            "length_km",
            number=stated,
            entity="SYN-LENGTH",
            entity_type="stated_length",
            doc=SYN_DOC_A,
            basis=Basis.UNKNOWN,
        ),
    )


def _precedence(bad: bool) -> RunContext:
    second_type = "SCHEDULE_B" if bad else "OTHER"
    return ctx(
        claim(
            "PRJ-1",
            "scope_km",
            number="10.00",
            entity="SYN-PROJECT",
            entity_type="PROJECT",
            doc=SYN_DOC_B,
        ),
        claim(
            "PRJ-2",
            "scope_km",
            number="12.00",
            entity="SYN-PROJECT",
            entity_type="PROJECT",
            doc=SYN_DOC_C,
        ),
        document_types={SYN_DOC_B: "SCHEDULE_B", SYN_DOC_C: second_type},
    )


CASES = [
    RuleCase("ARITH-TOTAL", arithmetic, _arith_total),
    RuleCase("NUM-WORDS", arithmetic, _num_words),
    RuleCase("CHAIN-ORDER", chainage_checks, _chain_order),
    RuleCase("CHAIN-LIMIT", chainage_checks, _chain_limit),
    RuleCase("COUNT-MISMATCH", consistency, _count_mismatch),
    RuleCase("ATTR-DRIFT", consistency, _attr_drift),
    RuleCase("BASIS-MIX", consistency, _basis_mix),
    RuleCase("EDITION-CITE", consistency, _edition_cite),
    RuleCase("CODE-LIMIT", shoulder_engine(_GENERAL_2015), _code_limit),
    RuleCase("BOQ-DUP", boq, _boq_dup),
    RuleCase("BOQ-UNIT", boq, _boq_unit),
    RuleCase("BOQ-QTY-LENGTH", boq, _boq_qty_length),
    RuleCase("IDENTITY", identity, _identity),
    RuleCase("WORKBOOK-ERROR", workbook, _workbook_error),
    RuleCase("INTERVAL-GAP", interval, _interval_gap),
    RuleCase("KMZ-SPACING", kmz, _kmz_spacing),
    RuleCase("DERIVATION", derivation, _derivation),
    RuleCase("PREC-AMBIGUOUS", precedence, _precedence),
]


def _is_rule(candidate: Candidate, rule_id: str) -> bool:
    return candidate.rule_id == rule_id or candidate.family == rule_id


@pytest.mark.parametrize("case", CASES, ids=[case.rule_id for case in CASES])
def test_rule_fires_on_defective_input(case: RuleCase) -> None:
    built = case.build(True)
    out = case.engine.run(built)
    fired = [c for c in out if _is_rule(c, case.rule_id)]
    assert fired, f"{case.rule_id}: no candidate, engine returned {[c.rule_id for c in out]}"
    claim_ids = {c.id for c in built.claims}
    for candidate in fired:
        assert set(candidate.claim_ids) <= claim_ids


@pytest.mark.parametrize("case", CASES, ids=[case.rule_id for case in CASES])
def test_rule_silent_on_corrected_input(case: RuleCase) -> None:
    out = case.engine.run(case.build(False))
    assert [c for c in out if _is_rule(c, case.rule_id)] == []


def test_every_rule_id_in_scope_has_a_case() -> None:
    expected = {
        "ARITH-TOTAL", "NUM-WORDS", "CHAIN-ORDER", "CHAIN-LIMIT", "COUNT-MISMATCH",
        "ATTR-DRIFT", "BASIS-MIX", "EDITION-CITE", "CODE-LIMIT", "BOQ-DUP", "BOQ-UNIT",
        "BOQ-QTY-LENGTH", "IDENTITY", "WORKBOOK-ERROR", "INTERVAL-GAP", "KMZ-SPACING",
        "DERIVATION", "PREC-AMBIGUOUS",
    }  # fmt: skip
    assert {case.rule_id for case in CASES} == expected
