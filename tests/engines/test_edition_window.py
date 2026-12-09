"""Edition citations are compared only for editions in force at the bid date."""

from __future__ import annotations

from datetime import date
from typing import Any, cast

from contracts.models import Claim
from roadster.engines.consistency import engine as consistency

from tests.known_answers.builders import (
    SYN_DOC_A,
    SYN_DOC_B,
    claim,
    ctx,
    shoulder_engine,
    shoulder_provision,
)


def _cited_pair() -> tuple[Claim, Claim]:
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
    return schedule, dpr


def test_consistency_abstains_when_no_provision_gives_the_edition_window() -> None:
    schedule, dpr = _cited_pair()
    assert consistency.run(cast(Any, ctx(schedule, dpr, bid_date=date(2016, 6, 1)))) == []


def test_consistency_flags_editions_both_in_force_at_bid_date() -> None:
    schedule, dpr = _cited_pair()
    old = shoulder_provision(
        "SYN-PROV-IRC-2015", threshold="1.50", issue=date(2015, 1, 1), citation="IRC:SP:73-2015"
    )
    new = shoulder_provision(
        "SYN-PROV-IRC-2018", threshold="2.50", issue=date(2016, 1, 1), citation="IRC:SP:73-2018"
    )
    out = consistency.run(
        cast(Any, ctx(schedule, dpr, provisions=(old, new), bid_date=date(2016, 6, 1)))
    )
    assert [c.family for c in out] == ["EDITION-CITE"]


def test_compliance_abstains_on_edition_without_bid_date() -> None:
    old = shoulder_provision(
        "SYN-PROV-IRC-2015", threshold="1.50", issue=date(2015, 1, 1), citation="IRC:SP:73-2015"
    )
    new = shoulder_provision(
        "SYN-PROV-IRC-2018", threshold="2.50", issue=date(2018, 1, 1), citation="IRC:SP:73-2018"
    )
    _, dpr = _cited_pair()
    out = shoulder_engine(old, new).run(cast(Any, ctx(dpr, provisions=(old, new))))
    assert [c for c in out if c.family == "EDITION-CITE"] == []
