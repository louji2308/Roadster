"""Hard negatives H01-H07 from docs/Idea.md section 6.4 and docs/IMPLEMENTATION_PLAN.md Appendix A.

Each hard negative must stay silent. The comment in each test names the rule it would otherwise
trigger. Where the current code cannot satisfy a hard negative, the test is an explicit strict
xfail with the reason; nothing is faked as a pass.
"""

from __future__ import annotations

from datetime import date
from typing import cast

import pytest
from contracts.models import AuthorityLevel, Basis, Candidate, Claim, EmptyState, Provision
from contracts.protocols import RunContext as EngineRunContext
from roadster.engines.arithmetic import engine as arithmetic
from roadster.engines.boq import engine as boq
from roadster.engines.chainage_checks import engine as chainage_checks
from roadster.engines.consistency import engine as consistency

from tests.known_answers.builders import (
    SYN_BOQ,
    SYN_DOC_A,
    SYN_DOC_B,
    SYN_DOC_C,
    boq_line,
    claim,
    shoulder_engine,
    shoulder_provision,
)
from tests.known_answers.builders import ctx as _builder_ctx


def ctx(
    *claims: Claim,
    provisions: tuple[Provision, ...] = (),
    bid_date: date | None = None,
) -> EngineRunContext:
    # The builder returns the frozen roadster RunContext dataclass, whose fields mypy treats as
    # read-only, so it is not structurally a contracts.protocols.RunContext. At runtime it has
    # every field the protocol requires.
    return cast(EngineRunContext, _builder_ctx(*claims, provisions=provisions, bid_date=bid_date))


def _rule(candidates: list[Candidate], rule_id: str) -> list[Candidate]:
    return [c for c in candidates if c.rule_id == rule_id or c.family == rule_id]


def _equation(offset: str) -> Claim:
    return claim(
        "EQ-1",
        "station_equation",
        number=offset,
        entity="SYN-EQUATION-1",
        entity_type="station_equation",
        doc=SYN_DOC_B,
        basis=Basis.UNKNOWN,
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "not implemented: station-equation model; consistency and chainage_checks skip every "
        "EXISTING-vs-DESIGN chainage pair, so a difference no equation explains is also silent"
    ),
)
def test_h01_existing_vs_design_chainage_explained_by_station_equation() -> None:
    # Would otherwise trigger: ATTR-DRIFT (chainage differs across documents) or BASIS-MIX.
    existing = claim(
        "CH-EX",
        "chainage",
        number="1000",
        chainage="1000",
        entity_type="STRUCTURE",
        entity="BR-EXAMPLE-01",
        doc=SYN_DOC_A,
        basis=Basis.EXISTING,
    )
    design = claim(
        "CH-DS",
        "chainage",
        number="1050",
        chainage="1050",
        entity_type="STRUCTURE",
        entity="BR-EXAMPLE-01",
        doc=SYN_DOC_B,
        basis=Basis.DESIGN,
    )
    explained = ctx(existing, design, _equation("50.00"))
    assert consistency.run(explained) == []
    assert chainage_checks.run(explained) == []
    # A station equation with a 0.00 offset explains nothing: the 50 m gap must be reported.
    unexplained = ctx(existing, design, _equation("0.00"))
    assert consistency.run(unexplained) != []


def test_h02_subtotal_difference_explained_by_clause_1_3_rounding() -> None:
    # Would otherwise trigger: ARITH-TOTAL (SUBTOTAL != SUM OF COMPONENTS).
    # Three lines of 0.333 sum to 0.999, which rounds to 1.00 at 2 dp (Clause 1.3). Rounding
    # each line first would give 0.99 and a false difference.
    lines = [
        item
        for n in (1, 2, 3)
        for item in boq_line(f"ROW-{n}", code="ITEM-1", amount="0.333", doc=SYN_BOQ)
    ]
    total = boq_line("ROW-T", code="SUB-TOTAL", amount="1.00", doc=SYN_BOQ)
    assert arithmetic.run(ctx(*lines, *total)) == []


def test_h02_line_difference_explained_by_clause_1_3_rounding() -> None:
    # Would otherwise trigger: ARITH-TOTAL (AMOUNT != QUANTITY x RATE).
    # 3.333 x 3.000 = 9.999, which is 10.00 at 2 dp. The difference is below the stated precision.
    line = boq_line("ROW-1", code="ITEM-1", quantity="3.333", rate="3.000", amount="10.00")
    assert arithmetic.run(ctx(*line)) == []


@pytest.mark.parametrize("total_code", ["SUB-TOTAL", "CARRIED-FWD"])
def test_h03_total_lines_are_not_duplicate_items(total_code: str) -> None:
    # Would otherwise trigger: BOQ-DUP. Total and carried-forward lines share unit, quantity and
    # rate with each other, but they are not items billed twice.
    out = boq.run(
        ctx(
            *boq_line("ROW-1", code="ITEM-1", unit="SQM", quantity="10.00", rate="5.00"),
            *boq_line("ROW-2", code=total_code, unit="SQM", quantity="10.00", rate="5.00"),
            *boq_line("ROW-3", code=total_code, unit="SQM", quantity="10.00", rate="5.00"),
        )
    )
    assert _rule(out, "BOQ-DUP") == []


def test_h04_deck_and_carriageway_widths_under_distinct_attributes_are_not_compared() -> None:
    # Would otherwise trigger: ATTR-DRIFT (width differs across documents).
    # The control shows the same values under one attribute name do fire, so the silence comes
    # from the distinct definitions, which the extractor files under distinct attributes.
    deck = claim(
        "W-DECK",
        "deck_width_m",
        number="12.00",
        literal="Deck width (m) 12.00",
        entity="SYN-SECTION-1",
        doc=SYN_DOC_A,
    )
    carriageway = claim(
        "W-CWY",
        "carriageway_width_m",
        number="7.50",
        literal="Carriageway width (m) 7.50",
        entity="SYN-SECTION-1",
        doc=SYN_DOC_B,
    )
    assert consistency.run(ctx(deck, carriageway)) == []
    same_name = [
        claim("W-A", "width_m", number="12.00", entity="SYN-SECTION-1", doc=SYN_DOC_A),
        claim("W-B", "width_m", number="7.50", entity="SYN-SECTION-1", doc=SYN_DOC_B),
    ]
    assert _rule(consistency.run(ctx(*same_name)), "ATTR-DRIFT") != []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "not implemented: width-definition field on claims; ATTR-DRIFT compares 'width_m' "
        "values from deck and carriageway definitions as if they were the same measure"
    ),
)
def test_h04_same_width_label_with_different_definitions_is_not_drift() -> None:
    # Would otherwise trigger: ATTR-DRIFT. Deck width and carriageway width under one label.
    deck = claim(
        "W-DECK",
        "width_m",
        number="12.00",
        literal="Deck width 12.00 m",
        entity="SYN-SECTION-1",
        doc=SYN_DOC_A,
    )
    carriageway = claim(
        "W-CWY",
        "width_m",
        number="7.50",
        literal="Carriageway width 7.50 m",
        entity="SYN-SECTION-1",
        doc=SYN_DOC_B,
    )
    assert consistency.run(ctx(deck, carriageway)) == []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "not implemented: bid-date edition applicability; consistency._editions compares cited "
        "years across documents with no bid date, so an older edition that governed is flagged"
    ),
)
def test_h05_older_edition_governing_at_bid_date_is_not_inconsistent() -> None:
    # Would otherwise trigger: EDITION-CITE. Schedule cites IRC:SP:73-2015, which governed at the
    # bid date 2016-06-01. The DPR cites IRC:SP:73-2018, issued later, which is the current one.
    schedule = claim(
        "ED-SCHED",
        "edition_citation",
        text="IRC:SP:73-2015",
        entity="SYN-SPEC-1",
        entity_type="spec",
        doc=SYN_DOC_A,
    )
    dpr = claim(
        "ED-DPR",
        "edition_citation",
        text="IRC:SP:73-2018",
        entity="SYN-SPEC-1",
        entity_type="spec",
        doc=SYN_DOC_B,
    )
    assert consistency.run(ctx(schedule, dpr, bid_date=date(2016, 6, 1))) == []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "not implemented: ComplianceEngine._edition_candidates takes the most recent issue of a "
        "code, not the edition in force at the bid date"
    ),
)
def test_h05_compliance_citation_of_edition_in_force_at_bid_date() -> None:
    # Would otherwise trigger: EDITION-CITE via the compliance engine. The 2018 edition was issued
    # after the bid date 2016-06-01, so the 2015 citation is the one that governed.
    old = shoulder_provision(
        "SYN-PROV-IRC-2015",
        threshold="1.50",
        issue=date(2015, 1, 1),
        citation="IRC:SP:73-2015",
    )
    new = shoulder_provision(
        "SYN-PROV-IRC-2018",
        threshold="2.50",
        issue=date(2018, 1, 1),
        citation="IRC:SP:73-2018",
    )
    cited = claim(
        "ED-DPR",
        "edition_citation",
        text="as per IRC:SP:73-2015",
        entity="SYN-SPEC-1",
        entity_type="spec",
    )
    out = shoulder_engine(old, new).run(
        ctx(cited, provisions=(old, new), bid_date=date(2016, 6, 1))
    )
    assert _rule(out, "EDITION-CITE") == []


def test_h06_explicit_nil_table_agreeing_with_zero_is_silent() -> None:
    # Would otherwise trigger: COUNT-MISMATCH, if a NIL table were read as a count or as missing.
    # The ledger writes a NIL cell as an empty-state claim with no value. The engine drops it,
    # which keeps this silent, but so it also drops MISSING cells (see the xfail below).
    nil = claim(
        "CNT-NIL",
        "structure_count",
        literal="nil",
        empty_state=EmptyState.NIL,
        entity="SYN-SECTION-1",
        doc=SYN_DOC_A,
    )
    zero_b = claim("CNT-B", "structure_count", number="0", entity="SYN-SECTION-1", doc=SYN_DOC_B)
    zero_c = claim("CNT-C", "structure_count", number="0", entity="SYN-SECTION-1", doc=SYN_DOC_C)
    assert _rule(consistency.run(ctx(nil, zero_b, zero_c)), "COUNT-MISMATCH") == []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "not implemented: NIL is not read as an explicit zero; consistency._counts drops every "
        "count claim without a value, so a NIL table is treated like a missing one"
    ),
)
def test_h06_explicit_nil_table_is_an_explicit_zero_not_missing() -> None:
    # Would otherwise trigger: nothing; the NIL is a stated zero, so a count of 2 elsewhere is a
    # real COUNT-MISMATCH. Today the NIL is dropped and the conflict is silent.
    nil = claim(
        "CNT-NIL",
        "structure_count",
        literal="nil",
        empty_state=EmptyState.NIL,
        entity="SYN-SECTION-1",
        doc=SYN_DOC_A,
    )
    two_b = claim("CNT-B", "structure_count", number="2", entity="SYN-SECTION-1", doc=SYN_DOC_B)
    two_c = claim("CNT-C", "structure_count", number="2", entity="SYN-SECTION-1", doc=SYN_DOC_C)
    assert _rule(consistency.run(ctx(nil, two_b, two_c)), "COUNT-MISMATCH") != []


def test_h07_schedule_d_deviation_overrides_general_standard() -> None:
    # Would otherwise trigger: CODE-LIMIT. The general standard (1.50 m) flags 1.20 m. The
    # Schedule D deviation (1.00 m) governs, and 1.20 m complies with it.
    general = shoulder_provision("SYN-PROV-GENERAL-2015", threshold="1.50")
    deviation = shoulder_provision(
        "SYN-PROV-SCHED-D",
        threshold="1.00",
        issue=date(2019, 1, 1),
        authority=AuthorityLevel.PROJECT_SCHEDULE,
        citation="SYN-SCHED-D clause 1",
    )
    width = claim(
        "SEC-W", "shoulder_width_m", number="1.20", entity="SYN-SECTION-1", entity_type="section"
    )
    bid = date(2020, 1, 1)
    general_only = shoulder_engine(general).run(ctx(width, provisions=(general,), bid_date=bid))
    assert [c.family for c in general_only] == ["CODE-LIMIT"]
    with_deviation = shoulder_engine(general, deviation).run(
        ctx(width, provisions=(general, deviation), bid_date=bid)
    )
    assert with_deviation == []
