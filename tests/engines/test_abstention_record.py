"""Abstentions are recorded as coverage, never as findings or silent skips (PLAN D-31)."""

from __future__ import annotations

from datetime import date
from typing import Any

from contracts.models import Candidate, Claim
from roadster.coverage import RULE_INPUTS, RuleSpec, build_coverage, rule_coverage_records
from roadster.engines.compliance.engine import ABSTAIN_NO_BID_DATE
from roadster.engines.consistency import engine as consistency
from roadster.engines.derivation import engine as derivation
from roadster.pipeline.engines import Abstention, DiscoveredEngine, RunContext, run_engines

from tests.known_answers.builders import (
    SYN_DOC_A,
    SYN_DOC_B,
    claim,
    ctx,
    shoulder_engine,
    shoulder_provision,
)


def _cited(doc: str, text: str, claim_id: str) -> Claim:
    return claim(
        claim_id,
        "edition_citation",
        text=text,
        entity="SYN-SPEC-1",
        entity_type="spec",
        doc=doc,
    )


def _run(engine: Any, context: RunContext) -> tuple[list[Candidate], list[Abstention]]:
    abstentions: list[Abstention] = []
    candidates = run_engines(
        [DiscoveredEngine("under-test", engine, None)], context, [], abstentions
    )
    return candidates, abstentions


def _edition_candidates(candidates: list[Candidate]) -> list[Candidate]:
    return [item for item in candidates if item.family == "EDITION-CITE"]


def test_edition_citation_without_bid_date_yields_no_candidate_and_one_abstention() -> None:
    old = shoulder_provision(
        "SYN-PROV-IRC-2015", threshold="1.50", issue=date(2015, 1, 1), citation="IRC:SP:73-2015"
    )
    new = shoulder_provision(
        "SYN-PROV-IRC-2018", threshold="2.50", issue=date(2018, 1, 1), citation="IRC:SP:73-2018"
    )
    dpr = _cited(SYN_DOC_B, "IRC:SP:73-2018", "ED-DPR")
    candidates, abstentions = _run(shoulder_engine(old, new), ctx(dpr, provisions=(old, new)))
    assert _edition_candidates(candidates) == []
    assert len(abstentions) == 1
    assert abstentions[0].rule_id == "EDITION-CITE"
    assert "no bid date" in abstentions[0].reason
    assert abstentions[0].claim_ids == ("ED-DPR",)


def test_edition_citation_with_bid_date_and_provision_in_force_emits_without_abstaining() -> None:
    old = shoulder_provision(
        "SYN-PROV-IRC-2015", threshold="1.50", issue=date(2015, 1, 1), citation="IRC:SP:73-2015"
    )
    new = shoulder_provision(
        "SYN-PROV-IRC-2018", threshold="2.50", issue=date(2018, 1, 1), citation="IRC:SP:73-2018"
    )
    schedule = _cited(SYN_DOC_A, "IRC:SP:73-2015", "ED-SCHED")
    dpr = _cited(SYN_DOC_B, "IRC:SP:73-2018", "ED-DPR")
    candidates, abstentions = _run(
        shoulder_engine(old, new),
        ctx(schedule, dpr, provisions=(old, new), bid_date=date(2016, 6, 1)),
    )
    edition = _edition_candidates(candidates)
    assert [item.claim_ids for item in edition] == [["ED-DPR"]]
    assert abstentions == []


def test_consistency_without_provision_in_force_abstains_with_the_missing_years() -> None:
    schedule = _cited(SYN_DOC_A, "IRC:SP:73-2015", "ED-SCHED")
    dpr = _cited(SYN_DOC_B, "IRC:SP:73-2018", "ED-DPR")
    candidates, abstentions = _run(consistency, ctx(schedule, dpr, bid_date=date(2016, 6, 1)))
    assert candidates == []
    assert abstentions == [
        Abstention(
            "EDITION-CITE",
            "no provision in force for IRC:SP:73 in 2015, 2018",
            ("ED-SCHED", "ED-DPR"),
        )
    ]


def test_a_tie_in_structure_counts_is_recorded_as_an_abstention() -> None:
    schedule = claim(
        "CNT-SCHED", "structure_count", number="4", entity="STRUCTURES", doc=SYN_DOC_A
    )
    dpr = claim("CNT-DPR", "structure_count", number="5", entity="STRUCTURES", doc=SYN_DOC_B)

    candidates, abstentions = _run(consistency, ctx(schedule, dpr))

    assert candidates == []
    assert len(abstentions) == 1
    assert abstentions[0].rule_id == "COUNT-MISMATCH"
    assert "tie" in abstentions[0].reason
    assert abstentions[0].claim_ids == ("CNT-SCHED", "CNT-DPR")


def test_two_limit_pairs_are_recorded_as_an_ambiguous_derivation() -> None:
    first = [
        claim("L1-START", "start_m", number="0", entity="PL", entity_type="project_limit", doc=SYN_DOC_A),
        claim("L1-END", "end_m", number="12500", entity="PL", entity_type="project_limit", doc=SYN_DOC_A),
    ]
    second = [
        claim("L2-START", "start_m", number="0", entity="PL", entity_type="project_limit", doc=SYN_DOC_B),
        claim("L2-END", "end_m", number="10000", entity="PL", entity_type="project_limit", doc=SYN_DOC_B),
    ]

    candidates, abstentions = _run(derivation, ctx(*first, *second))

    assert candidates == []
    assert len(abstentions) == 1
    assert abstentions[0].rule_id == "DERIVATION"
    assert "ambiguous" in abstentions[0].reason
    assert set(abstentions[0].claim_ids) == {"L1-START", "L1-END", "L2-START", "L2-END"}


def test_coverage_record_for_edition_cite_carries_the_abstained_reason() -> None:
    old = shoulder_provision(
        "SYN-PROV-IRC-2015", threshold="1.50", issue=date(2015, 1, 1), citation="IRC:SP:73-2015"
    )
    new = shoulder_provision(
        "SYN-PROV-IRC-2018", threshold="2.50", issue=date(2018, 1, 1), citation="IRC:SP:73-2018"
    )
    cited = [
        _cited(SYN_DOC_A, "IRC:SP:73-2015", "ED-SCHED"),
        _cited(SYN_DOC_B, "IRC:SP:73-2018", "ED-DPR"),
    ]
    _, abstentions = _run(shoulder_engine(old, new), ctx(*cited, provisions=(old, new)))
    extraction = {
        "records": [
            {
                "doc_id": doc,
                "unit": "document",
                "ref": None,
                "status": "read",
                "claims": 1,
                "reason": None,
            }
            for doc in (SYN_DOC_A, SYN_DOC_B)
        ]
    }
    specs = {"EDITION-CITE": RuleSpec(RULE_INPUTS["EDITION-CITE"], "EDITION-CITE")}
    coverage = build_coverage(extraction, claims=cited, specs=specs, abstentions=abstentions)
    [record] = [r for r in rule_coverage_records(coverage) if r.rule_id == "EDITION-CITE"]
    assert record.abstained == [ABSTAIN_NO_BID_DATE]
    assert coverage["abstained"] == [
        {"rule_id": "EDITION-CITE", "reason": ABSTAIN_NO_BID_DATE, "count": 2}
    ]
