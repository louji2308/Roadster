"""Abstentions: claim ids scoped like the claims, PDF-only subset, documents, and the not-recorded case."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store

from tests.api.test_overview import DOC_A, DOC_B, PROJECT, store_with_run

ABSTENTIONS: list[dict[str, Any]] = [
    {"rule_id": "SYN-RULE-X", "reason": "SYN reason", "claim_ids": ["CLM-PDF-A", "CLM-XLS-B"]},
]


def abstentions(store: Store) -> dict[str, Any]:
    response = TestClient(create_app(store=store)).get(f"/api/projects/{PROJECT}/abstentions")
    assert response.status_code == 200
    return response.json()


def scoped_ids(store: Store) -> dict[str, str]:
    view = store.workspace_view(PROJECT, all_claims=True)
    return {claim.id.split("~")[0]: claim.id for claim in view.claims}


def test_claim_ids_are_scoped_and_pdf_subset_excludes_workbook_claims(tmp_path: Path) -> None:
    store = store_with_run(tmp_path, abstentions=ABSTENTIONS)
    body = abstentions(store)
    scoped = scoped_ids(store)
    assert body["recorded"] is True
    (item,) = body["items"]
    assert item["rule_id"] == "SYN-RULE-X"
    assert item["reason"] == "SYN reason"
    assert item["claim_ids"] == [scoped["CLM-PDF-A"], scoped["CLM-XLS-B"]]
    assert item["pdf_claim_ids"] == [scoped["CLM-PDF-A"]]
    assert scoped["CLM-XLS-B"] not in item["pdf_claim_ids"]
    assert set(item) == {"rule_id", "reason", "claim_ids", "pdf_claim_ids", "doc_ids"}


def test_doc_ids_are_the_sorted_unique_documents_of_the_cited_claims(tmp_path: Path) -> None:
    store = store_with_run(tmp_path, abstentions=ABSTENTIONS)
    (item,) = abstentions(store)["items"]
    assert item["doc_ids"] == [DOC_A, DOC_B]


def test_no_abstention_file_is_recorded_as_none_not_as_unrecorded(tmp_path: Path) -> None:
    body = abstentions(store_with_run(tmp_path))
    assert body["recorded"] is True
    assert body["items"] == []


def test_view_without_the_abstentions_key_is_not_recorded(tmp_path: Path) -> None:
    store = store_with_run(tmp_path, recorded=False)
    body = abstentions(store)
    assert body["recorded"] is False
    assert body["items"] == []
    client = TestClient(create_app(store=store))
    overview = client.get(f"/api/projects/{PROJECT}/overview").json()
    assert overview["abstentions_recorded"] is False
    assert overview["abstentions"] == 0
