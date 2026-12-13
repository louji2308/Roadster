"""P10-03: a row with a code in one document and none in another is compared after rekeying.

Known answer, built in code: document A keys its bridge row by code BR-02; document B has the same
bridge at the same chainage in a row with no code (keyed by row position). Before rekeying, the
engines see two different entities and do not compare the widths. After the chainage link and the
rekey, both rows share the chainage key and the width difference fires ATTR-DRIFT.
"""

from __future__ import annotations

import pytest
from contracts.models import Basis, Claim
from roadster.engines.consistency import Consistency
from roadster.engines.precedence import PrecedenceEngine
from roadster.engines.units.engine import UnitMismatchEngine
from roadster.match.structure_links import (
    comparison_matches,
    link_structures,
    rekey_for_engines,
    structures_of,
)
from roadster.pipeline.engines import Abstention, DiscoveredEngine, RunContext, run_engines

from tests.known_answers.builders import claim

ROW = "table_row"


def _row(doc: str, key: str, chainage: str, kind: str, width: str) -> list[Claim]:
    return [
        claim(
            f"{doc}-{key}-ch",
            "chainage",
            number=chainage,
            chainage=chainage,
            entity=key,
            entity_type=ROW,
            doc=doc,
            basis=Basis.DESIGN,
        ),
        claim(
            f"{doc}-{key}-type",
            "structure_type",
            text=kind,
            entity=key,
            entity_type=ROW,
            doc=doc,
            basis=Basis.DESIGN,
        ),
        claim(
            f"{doc}-{key}-w",
            "carriageway_width_m",
            number=width,
            entity=key,
            entity_type=ROW,
            doc=doc,
            basis=Basis.DESIGN,
        ),
    ]


def _claims() -> list[Claim]:
    return [
        *_row("doc-a", "BR-02", "12340", "bridge", "7.5"),
        *_row("doc-b", "row-7", "12340", "bridge", "12.0"),
    ]


def _drift(claims: list[Claim]) -> list[str]:
    found = Consistency().run(RunContext(claims=tuple(claims)))
    return [item.reason_code for item in found if item.rule_id == "ATTR-DRIFT"]


def test_without_rekey_the_uncoded_row_is_not_compared() -> None:
    assert _drift(_claims()) == []


def test_after_the_chainage_link_and_rekey_the_width_drift_fires() -> None:
    claims = _claims()
    links = link_structures(structures_of(claims))
    assert [link.status for link in links] == ["LINKED"]

    rekeyed = rekey_for_engines(claims, links)

    assert _drift(rekeyed) == ["CARRIAGEWAY_WIDTH_M DIFFERS ACROSS DOCUMENTS"]
    # The stored claims are not changed; only the engine copies carry the shared key.
    assert {c.entity_key for c in claims} == {"BR-02", "row-7"}


def test_a_code_link_is_left_alone_by_the_rekey() -> None:
    claims = [
        *_row("doc-a", "BR-02", "12340", "bridge", "7.5"),
        *_row("doc-b", "BR-02", "12340", "bridge", "12.0"),
    ]
    links = link_structures(structures_of(claims))

    assert rekey_for_engines(claims, links) == claims


@pytest.mark.parametrize(
    ("left", "right", "reason"),
    [
        (("Km 12+340", "12340", "bridge"), ("Km 12+340", "12340", "culvert"), "different structure types"),
        (("Km 12+340", "12340", ""), ("Km 12+340", "12340", ""), "structure type is missing"),
        (("BR-02", "12340", "bridge"), ("BR-02", "13000", "bridge"), "different chainages"),
        (("BR-02", "12340", "bridge"), ("BR-02", "12340", "culvert"), "conflicting structure types"),
    ],
)
def test_all_comparisons_record_rejected_matches(
    left: tuple[str, str, str], right: tuple[str, str, str], reason: str
) -> None:
    claims = [*_row("doc-a", *left, "7.5"), *_row("doc-b", *right, "12")]
    claims[-4] = claims[-4].model_copy(update={"unit": "m"})
    claims[-1] = claims[-1].model_copy(update={"unit": "cm"})
    links = link_structures(structures_of(claims))
    working = rekey_for_engines(claims, links)
    ctx = RunContext(claims=tuple(working), structure_matches=comparison_matches(claims, links, working))
    engines = [
        DiscoveredEngine("consistency", Consistency(), None),
        DiscoveredEngine("precedence", PrecedenceEngine(), None),
        DiscoveredEngine("units", UnitMismatchEngine(), None),
    ]
    notes: list[str] = []
    abstentions: list[Abstention] = []
    assert run_engines(engines, ctx, notes, abstentions) == []
    assert notes == []
    assert {item.rule_id for item in abstentions} >= {"ATTR-DRIFT", "PREC-AMBIGUOUS", "UNIT-MISMATCH"}
    assert all(reason in item.reason for item in abstentions)


def test_distinct_codes_at_the_same_chainage_are_not_rekeyed() -> None:
    claims = [
        *_row("doc-a", "BR-02", "12340", "bridge", "7.5"),
        *_row("doc-b", "BR-03", "12340", "bridge", "12"),
    ]
    links = link_structures(structures_of(claims))
    assert any("different explicit structure codes" in link.reason for link in links)
    assert rekey_for_engines(claims, links) == claims


def test_a_real_match_still_reaches_precedence_after_rekeying() -> None:
    claims = _claims()
    links = link_structures(structures_of(claims))
    working = rekey_for_engines(claims, links)
    ctx = RunContext(claims=tuple(working), structure_matches=comparison_matches(claims, links, working))
    [candidate] = PrecedenceEngine().run(ctx)
    assert candidate.claim_ids == [claims[2].id, claims[5].id]


@pytest.mark.parametrize(
    ("missing", "reason"),
    [("basis", "measurement basis"), ("revision", "source revision"), ("unit", "measurement unit")],
)
def test_a_code_match_can_still_have_unresolved_measurement_context(missing: str, reason: str) -> None:
    claims = [
        *_row("doc-a", "BR-02", "12340", "bridge", "7.5"),
        *_row("doc-b", "BR-02", "12340", "bridge", "12"),
    ]
    left, right = claims[2], claims[5]
    changes: dict[str, dict[str, object]] = {
        "basis": {"basis": Basis.UNKNOWN},
        "revision": {"anchor": right.anchor.model_copy(update={"revision": "unknown"})},
        "unit": {"unit": "m"},
    }
    claims[5] = right.model_copy(update=changes[missing])
    links = link_structures(structures_of(claims))
    assert [link.status for link in links] == ["LINKED"]
    matches = comparison_matches(claims, links)
    abstention = matches.abstention(left, claims[5])
    assert abstention and reason in abstention
