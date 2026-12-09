"""Cross-document known answers: the same structure in two documents shares an entity key."""

from __future__ import annotations

from typing import cast

from contracts.models import Basis, Claim
from contracts.protocols import RunContext as EngineRunContext
from roadster.engines.consistency import engine as consistency
from roadster.engines.extra_b import engine as extra_b
from roadster.ledger.claims import Table, TableContext, table_to_claims

from tests.known_answers.builders import SYN_DOC_A, SYN_DOC_B, claim
from tests.known_answers.builders import ctx as _builder_ctx

SCHEDULE = "SCHEDULE_B"
REPORT = "REPORT"
TYPES = {SYN_DOC_A: SCHEDULE, SYN_DOC_B: REPORT}


def ctx(*claims: Claim, document_types: dict[str, str] | None = None) -> EngineRunContext:
    # Same cast as test_hard_negatives: the builder's frozen dataclass is not structurally the
    # contracts.protocols.RunContext, though at runtime it has every field the protocol needs.
    return cast(EngineRunContext, _builder_ctx(*claims, document_types=document_types))


def _structure(cid: str, code: str, chainage: str, doc: str) -> Claim:
    return claim(
        cid,
        "chainage",
        number=chainage,
        chainage=chainage,
        entity=code,
        entity_type="STRUCTURE",
        doc=doc,
        basis=Basis.DESIGN,
    )


def _ledger_rows(doc_id: str, rows: list[list[str]]) -> list[Claim]:
    header = ["Sl. No.", "Structure", "Chainage", "Qty (cum)"]
    context = TableContext(doc_id=doc_id, revision="R1", extractor="fixture", basis=Basis.DESIGN)
    return list(table_to_claims(Table.from_rows([header, *rows]), context).claims)


def test_structure_listed_in_schedule_but_not_report_fires_count_mismatch() -> None:
    schedule = [
        _structure("S-A1", "BR-01", "12340", SYN_DOC_A),
        _structure("S-A2", "BR-02", "13000", SYN_DOC_A),
    ]
    report = [_structure("S-B1", "BR-01", "12340", SYN_DOC_B)]
    out = extra_b.run(ctx(*schedule, *report, document_types=TYPES))
    count = [c for c in out if c.rule_id == "COUNT-MISMATCH"]
    assert [c.claim_ids for c in count] == [["S-A2"]]


def test_same_structure_set_in_both_documents_is_silent() -> None:
    schedule = [_structure("S-A1", "BR-01", "12340", SYN_DOC_A)]
    report = [_structure("S-B1", "BR-01", "12340", SYN_DOC_B)]
    out = extra_b.run(ctx(*schedule, *report, document_types=TYPES))
    assert [c for c in out if c.rule_id == "COUNT-MISMATCH"] == []


def test_same_code_with_different_chainage_is_compared_across_documents() -> None:
    first = _ledger_rows(SYN_DOC_A, [["1", "BR-02 Minor bridge", "Km 12+340", "10"]])
    second = _ledger_rows(SYN_DOC_B, [["1", "BR-02 Minor bridge", "Km 13+000", "10"]])
    out = consistency.run(ctx(*first, *second))
    drift = [c for c in out if c.reason_code == "CHAINAGE DIFFERS ACROSS DOCUMENTS"]
    assert len(drift) == 1
    assert drift[0].rule_id == "ATTR-DRIFT"
