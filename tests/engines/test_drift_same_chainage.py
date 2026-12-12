"""P3-23: a chainage key must not fuse two different items at one location."""

from typing import Any

from contracts.models import Basis, Claim
from roadster.engines.consistency import Consistency
from roadster.ledger.claims import Table, TableContext, table_to_claims
from roadster.pipeline.engines import RunContext

from tests.known_answers.builders import claim


def _row(doc: str, description: str, width: str) -> list[Claim]:
    shared: dict[str, Any] = {"entity": "Km 12+340", "doc": doc, "basis": Basis.DESIGN}
    return [
        claim(f"{doc}-desc", "description", text=description, chainage="12340", **shared),
        claim(f"{doc}-width", "carriageway_width_m", number=width, **shared),
    ]


def _run(*claims: Claim):
    return Consistency().run(RunContext(claims=tuple(claims)))


def test_a_culvert_and_a_bridge_at_one_chainage_do_not_drift() -> None:
    candidates = _run(
        *_row("doc-a", "Culvert CD-09", "7.5"),
        *_row("doc-b", "Bridge at 12+340", "12.0"),
    )

    assert [item for item in candidates if item.rule_id == "ATTR-DRIFT"] == []


def test_the_same_item_with_two_widths_still_drifts() -> None:
    candidates = _run(
        *_row("doc-a", "Bridge at 12+340", "7.5"),
        *_row("doc-b", "Bridge at 12+340", "12.0"),
    )

    drift = [item for item in candidates if item.rule_id == "ATTR-DRIFT"]
    assert len(drift) == 1
    assert drift[0].reason_code == "CARRIAGEWAY_WIDTH_M DIFFERS ACROSS DOCUMENTS"


def _table_row(doc: str, description: str, width: str):
    table = Table.from_rows(
        [
            ["Description", "Chainage", "Carriageway width (m)"],
            [description, "Km 12+340", width],
        ]
    )
    context = TableContext(doc_id=doc, revision="R1", extractor="fixture", basis=Basis.DESIGN)
    return list(table_to_claims(table, context).claims)


def test_real_table_rows_at_one_chainage_are_two_items() -> None:
    claims = [
        *_table_row("doc-a", "Culvert CD-09", "7.5"),
        *_table_row("doc-b", "Bridge at 12+340", "12.0"),
    ]

    assert _run(*claims) == []


def test_real_table_rows_for_one_item_still_drift() -> None:
    claims = [
        *_table_row("doc-a", "Bridge at 12+340", "7.5"),
        *_table_row("doc-b", "Bridge at 12+340", "12.0"),
    ]

    assert [item.reason_code for item in _run(*claims)] == [
        "CARRIAGEWAY_WIDTH_M DIFFERS ACROSS DOCUMENTS"
    ]


def test_a_document_without_a_description_still_drifts() -> None:
    left = claim(
        "doc-a-width",
        "carriageway_width_m",
        number="7.5",
        entity="Km 12+340",
        doc="doc-a",
        basis=Basis.DESIGN,
    )
    right = claim(
        "doc-b-width",
        "carriageway_width_m",
        number="12.0",
        entity="Km 12+340",
        doc="doc-b",
        basis=Basis.DESIGN,
    )

    candidates = _run(left, right)

    assert [item for item in candidates if item.rule_id == "ATTR-DRIFT"]
