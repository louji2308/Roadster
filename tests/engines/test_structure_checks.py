"""P10-08: structures missing from another list, and the checks that cannot run. Inputs built in code."""

from __future__ import annotations

from contracts.models import Claim
from roadster.engines.structures.engine import engine
from roadster.ledger.claims import TableContext, rows_to_claims
from roadster.pipeline.engines import Abstention, DiscoveredEngine, RunContext, run_engines

from tests.known_answers.builders import claim


def _structure(doc: str, key: str, chainage: str, kind: str = "bridge") -> list[Claim]:
    return [
        claim(
            f"{doc}-{key}-t",
            "structure_type",
            text=kind,
            entity=key,
            entity_type="table_row",
            doc=doc,
        ),
        claim(
            f"{doc}-{key}-c",
            "chainage",
            number=chainage,
            chainage=chainage,
            entity=key,
            entity_type="table_row",
            doc=doc,
        ),
    ]


def _list(doc: str, *chainages: str, kind: str = "bridge") -> list[Claim]:
    out: list[Claim] = []
    for index, chainage in enumerate(chainages, start=1):
        out.extend(_structure(doc, f"{doc}-{index}", chainage, kind))
    return out


def _run(claims: list[Claim], lineage: dict[str, str] | None = None):
    abstentions: list[Abstention] = []
    ctx = RunContext(claims=tuple(claims), document_lineage=lineage or {})
    notes: list[str] = []
    candidates = run_engines([DiscoveredEngine("structures", engine, None)], ctx, notes, abstentions)
    return candidates, abstentions, notes


def test_explicit_clearance_is_read_and_reported_as_missing_a_limit() -> None:
    batch = rows_to_claims(
        [["Structure", "Chainage", "Vertical clearance (m)"], ["Bridge", "Km 0+100", "5.2"]],
        TableContext(doc_id="D1", revision="R1", extractor="pdfplumber"),
    )
    [clearance] = [item for item in batch.claims if item.attribute == "vertical_clearance_m"]
    assert str(clearance.value_decimal) == "5.2"
    candidates, abstentions, notes = _run(list(batch.claims))
    assert candidates == [] and notes == []
    [result] = [item for item in abstentions if item.rule_id == "CLEARANCE-LIMIT"]
    assert result.claim_ids == (clearance.id,)
    assert "no governing clearance limit" in result.reason


def test_a_structure_absent_from_a_list_of_that_type_is_flagged() -> None:
    schedule = _list("SCH", "1000", "5000", "9000")
    report = _list("REP", "1000", "5000", "7000", "12000")
    candidates, _, notes = _run(schedule + report)
    assert notes == []
    flagged = {tuple(item.claim_ids) for item in candidates if item.rule_id == "STRUCT-MISSING"}
    # SCH has a bridge at 9000 and REP lists none near it; REP has 7000 and 12000, SCH none near them.
    assert ("SCH-SCH-3-t", "SCH-SCH-3-c") in flagged
    assert ("REP-REP-3-t", "REP-REP-3-c") in flagged
    assert {item.reason_code for item in candidates} == {"STRUCT_MISSING_IN:REP", "STRUCT_MISSING_IN:SCH"}


def test_a_structure_present_in_both_lists_is_not_flagged() -> None:
    schedule = _list("SCH", "1000", "5000", "9000")
    report = _list("REP", "1000", "5000", "9000")
    candidates, _, _ = _run(schedule + report)
    assert candidates == []


def test_a_list_too_short_to_be_a_list_for_the_type_flags_nothing() -> None:
    schedule = _list("SCH", "1000", "5000", "9000")
    report = _list("REP", "1000", "5000")  # two bridges: not a bridge list
    candidates, _, _ = _run(schedule + report)
    assert [item for item in candidates if "REP" in item.reason_code] == []
    assert all("SCH-SCH-3" not in " ".join(item.claim_ids) for item in candidates)


def test_a_nearby_structure_is_abstained_not_flagged() -> None:
    schedule = _list("SCH", "1000", "5000", "9000")
    report = _list("REP", "1000", "5000", "9040")  # 40 m away: a chainage drift
    candidates, abstentions, _ = _run(schedule + report)
    assert candidates == []
    near = [item for item in abstentions if item.rule_id == "STRUCT-MISSING"]
    assert near and "within 100 m" in near[0].reason


def test_revisions_of_one_document_are_not_compared_for_missing_structures() -> None:
    first = _list("V1", "1000", "5000", "9000")
    second = _list("V2", "1000", "5000", "7000", "12000")
    candidates, _, _ = _run(first + second, {"V1": "lin-a", "V2": "lin-a"})
    assert candidates == []


def test_a_span_claim_and_any_structure_record_the_checks_that_cannot_run() -> None:
    span = claim(
        "s1", "span_m", number="20", entity="BR-1", entity_type="table_row", doc="SCH"
    )
    candidates, abstentions, _ = _run([*_list("SCH", "1000"), span])
    assert candidates == []
    by_rule = {item.rule_id: item for item in abstentions}
    assert by_rule["SPAN-LIMIT"].claim_ids == ("s1",)
    assert "no provision gives a span limit" in by_rule["SPAN-LIMIT"].reason
    assert "vertical clearance claim" in by_rule["CLEARANCE-LIMIT"].reason


def test_no_structure_and_no_span_records_nothing() -> None:
    candidates, abstentions, _ = _run([claim("x", "shoulder_width_m", number="1.5")])
    assert candidates == [] and abstentions == []
