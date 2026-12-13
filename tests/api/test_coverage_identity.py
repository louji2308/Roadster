"""Coverage keeps document and page identity: page 1 of two documents is two units (P13-06).

The run is built through the real ``build_view`` from inline extraction records, then served by the API.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from contracts.models import Mode, Project
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.workspace.classify import READABLE
from roadster.workspace.packages import RUN_DIR, InventoryItem
from roadster.workspace.view import build_view, write_view

from tests.api.seeding import add_project

PROJECT = "P-COVERAGE-ID-01"
DOC_A, DOC_B = "SYN-DOC-A", "SYN-DOC-B"
SHA_A, SHA_B = "aa" * 32, "bb" * 32
PAGE_CLASS = "SYN-CLASS"


def _item(doc_id: str, path: str, digest: str) -> InventoryItem:
    return InventoryItem(
        path=path,
        size=1,
        sha256=digest,
        extension=".pdf",
        status=READABLE,
        reason=None,
        doc_id=doc_id,
        document_type="REPORT",
        revision="1",
        page_count=2,
    )


def _record(doc_id: str, page: int, status: str, claims: int) -> dict[str, Any]:
    return {
        "doc_id": doc_id,
        "unit": "page",
        "ref": page,
        "status": status,
        "claims": claims,
        "reason": None if status == "read" else "SYN-UNREAD",
    }


def _store(root: Path, *, recorded: bool = True) -> Store:
    """Two documents. Page 1 is read in A and unread in B; A also has a read page 2."""
    out = root / "out"
    out.mkdir(parents=True)
    (out / "findings.json").write_text(json.dumps({"findings": []}), encoding="utf-8")
    (out / "claims.json").write_text(json.dumps({"claims": []}), encoding="utf-8")
    records = [
        _record(DOC_A, 1, "read", 2),
        _record(DOC_A, 2, "read", 0),
        _record(DOC_B, 1, "abstained", 0),
    ]
    (out / "extraction.json").write_text(
        json.dumps({"records": records, "unmapped": []}), encoding="utf-8"
    )
    pages = [
        {"file_sha": SHA_A, "page_index": 1, "class": PAGE_CLASS},
        {"file_sha": SHA_A, "page_index": 2, "class": PAGE_CLASS},
        {"file_sha": SHA_B, "page_index": 1, "class": PAGE_CLASS},
    ]
    (out / "pagemap.json").write_text(json.dumps({"pages": pages}), encoding="utf-8")
    items = [_item(DOC_A, "SYN-A.pdf", SHA_A), _item(DOC_B, "SYN-B.pdf", SHA_B)]
    project = Project(id=PROJECT, code=PROJECT, mode=Mode.REAL)
    counts = {"documents": 2, "documents_read": 1, "candidates": 0}
    payload = build_view(out, project, items, Mode.REAL, {}, [], counts)
    if not recorded:
        payload.pop("abstentions")
    store = Store(root / "data")
    add_project(store, PROJECT)
    store.write_run_status(
        PROJECT, {"job_id": "SYN-JOB", "state": "COMPLETED", "stage": "store", "error": None}
    )
    write_view(store.workspace_dir(PROJECT) / RUN_DIR, payload)
    return Store(root / "data")


def _get(store: Store, suffix: str) -> dict[str, Any]:
    response = TestClient(create_app(store=store)).get(f"/api/projects/{PROJECT}/{suffix}")
    assert response.status_code == 200
    return response.json()


def test_page_one_of_two_documents_is_two_distinct_units(tmp_path: Path) -> None:
    units = _get(_store(tmp_path), "coverage")["units"]
    pages = [(unit["doc_id"], unit["ref"], unit["status"]) for unit in units if unit["unit"] == "page"]
    assert len(pages) == 3
    assert len({(doc_id, ref) for doc_id, ref, _status in pages}) == 3
    page_one = {doc_id: status for doc_id, ref, status in pages if ref == 1}
    # The same page number keeps each document's own status: it is not merged across documents.
    assert page_one == {DOC_A: "read", DOC_B: "abstained"}


def test_document_rows_and_unassessed_pages_keep_their_own_document(tmp_path: Path) -> None:
    body = _get(_store(tmp_path), "coverage")
    rows = {row["doc_id"]: row for row in body["documents"]}
    assert (rows[DOC_A]["eligible"], rows[DOC_A]["checked"], rows[DOC_A]["unassessed"]) == (2, 2, 0)
    assert rows[DOC_A]["unreadable_pages"] == []
    assert (rows[DOC_B]["eligible"], rows[DOC_B]["checked"], rows[DOC_B]["unassessed"]) == (1, 0, 1)
    assert rows[DOC_B]["unreadable_pages"] == [1]
    # Page 1 of B is the only unassessed page, and it is attributed to B, not to A.
    assert [(row["doc_id"], row["page"]) for row in body["unassessed_pages"]] == [(DOC_B, 1)]
    (page_class,) = body["pages"]
    assert (page_class["processed"], page_class["unreadable"]) == (2, 1)


def test_overview_counts_pages_per_document_not_per_page_number(tmp_path: Path) -> None:
    body = _get(_store(tmp_path), "overview")
    documents = {entry["doc_id"]: entry for entry in body["documents"]}
    assert (documents[DOC_A]["pages_read"], documents[DOC_A]["pages_unread"]) == (2, 0)
    assert (documents[DOC_B]["pages_read"], documents[DOC_B]["pages_unread"]) == (0, 1)
    assert (body["counts"]["pages_read"], body["counts"]["pages_unread"]) == (2, 1)


def test_older_run_without_abstention_records_is_unavailable_not_zero(tmp_path: Path) -> None:
    store = _store(tmp_path, recorded=False)
    abstentions = _get(store, "abstentions")
    assert abstentions["recorded"] is False
    assert abstentions["items"] == []
    overview = _get(store, "overview")
    assert overview["abstentions_recorded"] is False
    # Coverage still answers for such a run and keeps both documents' page 1.
    assert len([unit for unit in _get(store, "coverage")["units"] if unit["ref"] == 1]) == 2


def test_a_run_that_recorded_no_abstentions_says_recorded_with_none(tmp_path: Path) -> None:
    abstentions = _get(_store(tmp_path), "abstentions")
    assert abstentions["recorded"] is True
    assert abstentions["items"] == []
