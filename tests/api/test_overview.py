"""The run overview: totals summed from a stored run, in contract order, with file names only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from contracts.models import Mode, PdfLocation, Project, Severity, SheetLocation, Verdict
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.pipeline.cache import read_json
from roadster.workspace.classify import READABLE
from roadster.workspace.packages import RUN_DIR, InventoryItem
from roadster.workspace.view import VIEW_FILE, build_view, write_view

from tests.api.seeding import add_project, anchor, claim, finding

PROJECT = "P-OVERVIEW-01"
DIGEST = "ab" * 32
DOC_A, DOC_B, DOC_C = "SYN-DOC-A", "SYN-DOC-B", "SYN-DOC-C"
PDF = PdfLocation(page=1, bbox=(0.0, 0.0, 1.0, 1.0))
SHEET = SheetLocation(sheet="SYN", cell="A1")


def item(doc_id: str, path: str, document_type: str, revision: str) -> InventoryItem:
    return InventoryItem(
        path=path,
        size=1,
        sha256=DIGEST,
        extension=".pdf",
        status=READABLE,
        reason=None,
        doc_id=doc_id,
        document_type=document_type,
        revision=revision,
        page_count=1,
    )


def items() -> list[InventoryItem]:
    return [
        item(DOC_A, "SYN-FOLDER/SYN-PLAN rev 1.pdf", "REPORT", "1"),
        item(DOC_B, "SYN-PLAN rev 2.pdf", "REPORT", "2"),
        item(DOC_C, "SYN-SCHEDULE.pdf", "SCHEDULE_A", "0"),
    ]


def a_finding(finding_id: str, claim_ids: tuple[str, str], docs: tuple[str, str], **changes: Any):
    base = finding(finding_id, claim_ids)
    return base.model_copy(
        update={
            "evidence_pair": (anchor(PDF, docs[0]), anchor(SHEET, docs[1])),
            **changes,
        }
    )


def findings():
    return [
        a_finding(
            "SYN-F-1",
            ("CLM-PDF-A", "CLM-XLS-B"),
            (DOC_A, DOC_B),
            severity=Severity.MAJOR,
            verdict=Verdict.CONFLICT,
            family="SYN-FAM-B",
        ),
        a_finding(
            "SYN-F-2",
            ("CLM-PDF-A", "CLM-PDF-A"),
            (DOC_A, DOC_A),
            severity=Severity.MINOR,
            verdict=Verdict.NON_COMPLIANT,
            family="SYN-FAM-A",
        ),
    ]


def units() -> list[dict[str, Any]]:
    return [
        {"doc_id": DOC_A, "unit": "page", "ref": 1, "status": "read", "claims": 1, "reason": None},
        {"doc_id": DOC_A, "unit": "page", "ref": 2, "status": "abstained", "claims": 0, "reason": "SYN"},
        {"doc_id": DOC_B, "unit": "page", "ref": 1, "status": "read", "claims": 0, "reason": None},
    ]


def store_with_run(
    root: Path,
    *,
    abstentions: list[dict[str, Any]] | None = None,
    recorded: bool = True,
) -> Store:
    """Builds one stored run from inline records through build_view, then writes it as the API reads it."""
    out = root / "out"
    out.mkdir(parents=True)
    claims = [claim("CLM-PDF-A", PDF, DOC_A), claim("CLM-XLS-B", SHEET, DOC_B)]
    (out / "findings.json").write_text(
        json.dumps({"findings": [f.model_dump(mode="json") for f in findings()]}), encoding="utf-8"
    )
    (out / "claims.json").write_text(
        json.dumps({"claims": [c.model_dump(mode="json") for c in claims]}), encoding="utf-8"
    )
    (out / "extraction.json").write_text(json.dumps({"records": [], "unmapped": []}), encoding="utf-8")
    if abstentions is not None:
        (out / "abstentions.json").write_text(json.dumps(abstentions), encoding="utf-8")
    project = Project(id=PROJECT, code=PROJECT, mode=Mode.REAL)
    counts = {"documents": 3, "documents_read": 3, "candidates": 0}
    payload = build_view(out, project, items(), Mode.REAL, {}, [], counts)
    payload["coverage"]["units"] = units()
    payload["counts"]["pages_read"] = sum(1 for unit in units() if unit["status"] == "read")
    payload["counts"]["pages_unread"] = sum(1 for unit in units() if unit["status"] == "abstained")
    if not recorded:
        payload.pop("abstentions")
    store = Store(root / "data")
    add_project(store, PROJECT)
    store.write_run_status(
        PROJECT, {"job_id": "SYN-JOB", "state": "COMPLETED", "stage": "store", "error": None}
    )
    write_view(store.workspace_dir(PROJECT) / RUN_DIR, payload)
    return Store(root / "data")


def overview(store: Store) -> dict[str, Any]:
    response = TestClient(create_app(store=store)).get(f"/api/projects/{PROJECT}/overview")
    assert response.status_code == 200
    return response.json()


def test_totals_agree_with_the_stored_findings(tmp_path: Path) -> None:
    body = overview(store_with_run(tmp_path))
    assert body["counts"]["findings"] == 2
    assert body["counts"]["claims"] == 2
    assert body["counts"]["files"] == 3
    assert sum(entry["count"] for entry in body["by_severity"]) == body["counts"]["findings"]
    assert sum(entry["count"] for entry in body["by_verdict"]) == body["counts"]["findings"]
    assert sum(entry["count"] for entry in body["by_family"]) == body["counts"]["findings"]


def test_legacy_serial_comparison_is_excluded_from_review_and_overview(tmp_path: Path) -> None:
    store = store_with_run(tmp_path)
    run = store.workspace_dir(PROJECT) / RUN_DIR
    payload = read_json(run / VIEW_FILE)
    invalid, valid = payload["findings"]
    invalid["rule_id"] = "ATTR-DRIFT"
    # The older data also contains a same-document finding. Keep it available.
    for row in payload["claims"]:
        row["attribute"] = "serial_no"
    write_view(run, payload)

    client = TestClient(create_app(store=store))
    findings_response = client.get(f"/api/projects/{PROJECT}/findings")
    assert findings_response.status_code == 200
    assert [item["id"] for item in findings_response.json()["items"]] == [valid["id"]]
    assert client.get(f"/api/findings/{invalid['id']}").status_code == 404
    assert overview(store)["counts"]["findings"] == 1
    assert len(read_json(run / VIEW_FILE)["findings"]) == 2


def test_severity_and_verdict_keep_zeros_in_contract_order(tmp_path: Path) -> None:
    body = overview(store_with_run(tmp_path))
    assert [entry["key"] for entry in body["by_severity"]] == [item.value for item in Severity]
    assert {entry["key"]: entry["count"] for entry in body["by_severity"]} == {
        "CRITICAL": 0,
        "MAJOR": 1,
        "MINOR": 1,
        "ADVISORY": 0,
    }
    assert [entry["key"] for entry in body["by_verdict"]] == [item.value for item in Verdict]
    assert len(body["by_verdict"]) == 6
    assert {entry["key"]: entry["count"] for entry in body["by_verdict"]}["INCONCLUSIVE"] == 0


def test_by_family_lists_only_families_with_a_finding_in_key_order(tmp_path: Path) -> None:
    body = overview(store_with_run(tmp_path))
    assert body["by_family"] == [{"key": "SYN-FAM-A", "count": 1}, {"key": "SYN-FAM-B", "count": 1}]


def test_document_label_is_the_file_name_only(tmp_path: Path) -> None:
    body = overview(store_with_run(tmp_path))
    documents = {entry["doc_id"]: entry for entry in body["documents"]}
    assert set(documents) == {DOC_A, DOC_B, DOC_C}
    for entry in documents.values():
        assert "/" not in entry["label"] and "\\" not in entry["label"]
    assert documents[DOC_A]["label"] == "SYN-PLAN rev 1.pdf"
    assert documents[DOC_A]["document_type"] == "REPORT"
    assert documents[DOC_A]["revision"] == "1"


def test_revisions_of_one_document_share_a_lineage(tmp_path: Path) -> None:
    documents = {entry["doc_id"]: entry for entry in overview(store_with_run(tmp_path))["documents"]}
    assert documents[DOC_A]["lineage_id"] is not None
    assert documents[DOC_A]["lineage_id"] == documents[DOC_B]["lineage_id"]
    assert documents[DOC_C]["lineage_id"] is None


def test_findings_per_document_count_each_finding_once(tmp_path: Path) -> None:
    documents = {entry["doc_id"]: entry for entry in overview(store_with_run(tmp_path))["documents"]}
    assert documents[DOC_A]["findings"] == 2
    assert documents[DOC_B]["findings"] == 1
    assert documents[DOC_C]["findings"] == 0


def test_pages_per_document_come_from_the_coverage_units(tmp_path: Path) -> None:
    body = overview(store_with_run(tmp_path))
    documents = {entry["doc_id"]: entry for entry in body["documents"]}
    assert (documents[DOC_A]["pages_read"], documents[DOC_A]["pages_unread"]) == (1, 1)
    assert (documents[DOC_B]["pages_read"], documents[DOC_B]["pages_unread"]) == (1, 0)
    assert body["counts"]["pages_read"] == 2
    assert body["counts"]["pages_unread"] == 1


def test_abstention_side_reports_recorded_flag_and_count(tmp_path: Path) -> None:
    body = overview(store_with_run(tmp_path))
    assert body["abstentions_recorded"] is True
    assert body["abstentions"] == 0


def test_run_not_stored_returns_409_on_both_routes(tmp_path: Path) -> None:
    store = Store(tmp_path / "data")
    add_project(store, PROJECT)
    client = TestClient(create_app(store=store))
    for suffix in ("overview", "abstentions"):
        response = client.get(f"/api/projects/{PROJECT}/{suffix}")
        assert response.status_code == 409
        assert response.json()["code"] == "NOT_RUN"


def test_a_stored_run_without_input_records_reads_not_reported() -> None:
    from dataclasses import replace

    from contracts.models import Mode
    from roadster.workspace.overview import build_overview
    from roadster.workspace.view import WorkspaceView

    view = WorkspaceView(
        project_id="p",
        mode=Mode.REAL,
        run_id="run-x",
        counts={
            "files": 1, "readable_files": 1, "not_read_files": 0, "documents_attempted": 1,
            "documents_read": 1, "claims": 0, "findings": 0, "candidates": 0,
            "pages_read": 0, "pages_unread": 0,
        },
        steps={}, notes=[], findings=[], claims=[], assets=[], coverage=[], units=[], unmapped=[],
        assurance={}, documents={"D1": "folder/a.pdf"}, run_record={},
    )
    overview = build_overview(replace(view))
    (document,) = overview.documents
    assert document.label == "a.pdf"
    assert document.document_type == document.revision == "not reported"
    assert overview.abstentions_recorded is False
