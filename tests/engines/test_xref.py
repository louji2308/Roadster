from __future__ import annotations

from contracts.models import Claim
from roadster.engines.xref.engine import engine
from roadster.pipeline.engines import Abstention, DiscoveredEngine, run_engines

from tests.known_answers.builders import claim, ctx


def _abstentions(*claims: Claim) -> list[Abstention]:
    records: list[Abstention] = []
    notes: list[str] = []
    assert run_engines([DiscoveredEngine("xref", engine, None)], ctx(*claims), notes, records) == []
    assert notes == []
    return records


def test_dangling_reference_is_reported() -> None:
    xref = claim("x1", "cross_reference", text="Table 9.9", doc="D1")
    [record] = _abstentions(xref)
    assert record.rule_id == "XREF-DANGLING"
    assert record.claim_ids == ("x1",)
    assert "9.9" in record.reason


def test_resolved_reference_is_silent() -> None:
    xref = claim("x1", "cross_reference", text="Table 1.1", doc="D1")
    target = claim("t1", "table_caption", text="Table 1.1", doc="D1")
    assert _abstentions(xref, target) == []


def test_numbered_table_is_local_to_its_own_document() -> None:
    xref = claim("x1", "cross_reference", text="Table 1.1", doc="D1")
    target = claim("t1", "table_caption", text="Table 1.1", doc="D2")
    assert len(_abstentions(xref, target)) == 1


def test_drawing_label_resolves_against_bare_title_block_number() -> None:
    xref = claim("x1", "cross_reference", text="Drawing No. A-12", doc="D1")
    target = claim("d1", "drawing_number", text="A-12", doc="D2")
    assert _abstentions(xref, target) == []
