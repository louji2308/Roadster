"""P10-03: a row with a code in one document and none in another is compared after rekeying.

Known answer, built in code: document A keys its bridge row by code BR-02; document B has the same
bridge at the same chainage in a row with no code (keyed by row position). Before rekeying, the
engines see two different entities and do not compare the widths. After the chainage link and the
rekey, both rows share the chainage key and the width difference fires ATTR-DRIFT.
"""

from __future__ import annotations

from contracts.models import Basis, Claim
from roadster.engines.consistency import Consistency
from roadster.match.structure_links import link_structures, rekey_for_engines, structures_of
from roadster.pipeline.engines import RunContext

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
