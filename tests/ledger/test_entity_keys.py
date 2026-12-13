"""Ledger row entity keys: shared across documents when the row names a structure or chainage."""

from __future__ import annotations

from contracts.models import Basis
from roadster.ledger.claims import Table, TableContext, table_to_claims
from roadster.ledger.keys import is_document_local

HEADER = ["Sl. No.", "Structure", "Chainage", "Qty (cum)"]


def _context(doc_id: str) -> TableContext:
    return TableContext(doc_id=doc_id, revision="R1", extractor="fixture", basis=Basis.DESIGN)


def _keys(doc_id: str, rows: list[list[str]]) -> set[str]:
    batch = table_to_claims(Table.from_rows([HEADER, *rows]), _context(doc_id))
    return {claim.entity_key for claim in batch.claims}


def test_same_structure_code_shares_a_key_across_documents() -> None:
    first = _keys("doc-syn-a", [["1", "BR-02 Minor bridge", "Km 12+340", "10"]])
    second = _keys("doc-syn-b", [["1", "BR-02 Minor bridge", "Km 12+345", "12"]])
    assert first == second == {"BR-02"}
    assert not any(key.startswith("doc-syn") for key in first | second)


def test_different_structures_in_one_document_get_different_keys() -> None:
    keys = _keys(
        "doc-syn-a",
        [
            ["1", "BR-02 Minor bridge", "Km 12+340", "10"],
            ["2", "CU-07 Box culvert", "Km 13+000", "4"],
        ],
    )
    assert keys == {"BR-02", "CU-07"}


def test_row_without_code_keys_by_its_canonical_chainage() -> None:
    first = _keys("doc-syn-a", [["1", "Earthwork", "Km 12+340", "10"]])
    second = _keys("doc-syn-b", [["1", "Earthwork", "12.340", "10"]])
    assert first == second == {"Km 12+340"}


def test_row_with_no_code_and_no_chainage_is_document_local() -> None:
    first = _keys("doc-syn-a", [["1", "Earthwork", "", "10"]])
    second = _keys("doc-syn-b", [["1", "Earthwork", "", "10"]])
    (key_a,) = first
    (key_b,) = second
    assert is_document_local(key_a) and is_document_local(key_b)
    assert key_a != key_b


def test_repeated_code_in_one_table_is_document_local() -> None:
    keys = _keys(
        "doc-syn-a",
        [
            ["1", "BR-02 Minor bridge", "Km 12+340", "10"],
            ["2", "BR-02 Minor bridge", "Km 12+400", "3"],
        ],
    )
    assert len(keys) == 2
    assert all(is_document_local(key) for key in keys)


def test_a_document_local_key_reads_as_its_document_page_table_and_row() -> None:
    from roadster.ledger.keys import describe_key, document_local_key

    key = document_local_key("cost-0cc9a5", "p1", "t0", "r1")
    assert describe_key(key) == "cost (page 1, table 1, row 2)"
    assert "local:" not in describe_key(key) and "#" not in describe_key(key)
    assert describe_key(document_local_key("report-142511", "r5")) == "report (row 6)"
    assert describe_key("BR-02") == "BR-02"
