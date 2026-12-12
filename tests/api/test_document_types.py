"""Confirmed document types: the officer's type per file is stored, used by the run and counted in coverage.

Packages are built in code. The run is stopped right after staging, so these tests check what the
pipeline is handed and never read a document.
"""

from __future__ import annotations

import io
import threading
import time
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest
from contracts.models import Candidate, Mode, PdfLocation
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.jobs import JobRegistry
from roadster.api.store import Store
from roadster.pipeline.cache import read_json, write_json
from roadster.workspace.classify import READABLE
from roadster.workspace.limits import PackageLimits
from roadster.workspace.packages import PACKAGE_TYPES_FILE, InventoryItem
from roadster.workspace.view import _blocked_by_document, _coverage_rows

from tests.api.seeding import claim

PROJECT = "doc-types-test"
NEW_PROJECT = {"id": PROJECT, "code": "DT-TEST-01", "mode": "REAL", "bid_date": None, "chainage_limits_m": None}
LIMITS = PackageLimits(max_upload_bytes=50 * 1024 * 1024, max_entries=10, max_unpacked_bytes=8 * 1024 * 1024, max_ratio=200)
MEMBERS = [("dpr/schedule_b.pdf", b"%PDF-1.4 synthetic"), ("dpr/notes.pdf", b"%PDF-1.4 synthetic")]


def _zip_bytes(members: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members:
            archive.writestr(name, data)
    return buffer.getvalue()


def _client(tmp_path: Path, jobs: JobRegistry | None = None) -> TestClient:
    store = Store(data_dir=tmp_path / "data")
    return TestClient(create_app(store=store, jobs=jobs, limits=LIMITS))


def _with_package(client: TestClient) -> dict:
    client.post("/api/projects", json=NEW_PROJECT)
    upload = client.post(
        f"/api/projects/{PROJECT}/package",
        files={"file": ("p.zip", _zip_bytes(MEMBERS), "application/zip")},
    )
    assert upload.status_code == 201
    return upload.json()


def _wait(client: TestClient, job_id: str) -> dict:
    deadline = time.monotonic() + 60
    while True:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("COMPLETED", "FAILED") or time.monotonic() > deadline:
            return job
        time.sleep(0.05)


def _sha_of(manifest: dict, relative: str) -> str:
    return next(item["sha256"] for item in manifest["files"] if item["path"] == relative)


def test_a_confirmed_type_is_the_type_the_next_run_stages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = _client(tmp_path)
    manifest = _with_package(client)
    staged: dict[str, str] = {}

    def fake_pipeline(*, package: Path, out: Path, progress=None, page_store=None):
        documents = read_json(package / "manifest.json")["documents"]
        staged.update({item["sha256"]: item["type"] for item in documents})
        raise RuntimeError("stop after staging")

    monkeypatch.setattr("roadster.workspace.run.run_pipeline", fake_pipeline)
    response = client.put(
        f"/api/projects/{PROJECT}/package/files/dpr/notes.pdf/type", json={"type": "REPORT"}
    )
    assert response.status_code == 200
    assert response.json()["path"] == "dpr/notes.pdf"
    assert response.json()["document_type"] == "REPORT"
    assert response.json()["status"] == READABLE
    stored = tmp_path / "data" / "workspaces" / PROJECT / PACKAGE_TYPES_FILE
    assert stored.is_file()
    assert read_json(stored) == {"dpr/notes.pdf": "REPORT"}

    job = _wait(client, client.post(f"/api/projects/{PROJECT}/run").json()["job_id"])
    assert job["error"]["code"] == "PIPELINE_ERROR"
    assert staged == {
        _sha_of(manifest, "dpr/notes.pdf"): "REPORT",
        _sha_of(manifest, "dpr/schedule_b.pdf"): "SCHEDULE_B",
    }


def test_an_invalid_type_is_refused_422(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _with_package(client)
    response = client.put(
        f"/api/projects/{PROJECT}/package/files/dpr/notes.pdf/type", json={"type": "NOT_A_TYPE"}
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_schedule_set_is_accepted_and_is_the_effective_type(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _with_package(client)
    response = client.put(
        f"/api/projects/{PROJECT}/package/files/dpr/notes.pdf/type", json={"type": "SCHEDULE_SET"}
    )
    assert response.status_code == 200
    assert response.json()["document_type"] == "SCHEDULE_SET"
    assert response.json()["type_confirmed"] is True

    payload = client.get(f"/api/projects/{PROJECT}/package").json()
    notes = next(item for item in payload["files"] if item["path"] == "dpr/notes.pdf")
    assert notes["document_type"] == "SCHEDULE_SET"


def test_an_unknown_file_or_project_is_404(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _with_package(client)
    unknown_file = client.put(
        f"/api/projects/{PROJECT}/package/files/dpr/missing.pdf/type", json={"type": "REPORT"}
    )
    assert unknown_file.status_code == 404
    assert unknown_file.json()["code"] == "UNKNOWN_FILE"
    unknown_project = client.put(
        "/api/projects/no-such-project/package/files/dpr/notes.pdf/type", json={"type": "REPORT"}
    )
    assert unknown_project.status_code == 404


def test_a_type_change_is_refused_409_while_a_job_runs(tmp_path: Path) -> None:
    jobs = JobRegistry()
    client = _client(tmp_path, jobs)
    _with_package(client)
    release = threading.Event()

    def hold(report: Callable[[str, float], None]) -> None:
        release.wait(30)

    jobs.start("run", Mode.REAL, hold, owner=PROJECT)
    try:
        response = client.put(
            f"/api/projects/{PROJECT}/package/files/dpr/notes.pdf/type", json={"type": "REPORT"}
        )
        assert response.status_code == 409
        assert response.json()["code"] == "RUN_IN_PROGRESS"
        assert not (tmp_path / "data" / "workspaces" / PROJECT / PACKAGE_TYPES_FILE).exists()
    finally:
        release.set()


def test_an_other_document_is_flagged_with_the_candidates_it_derived(tmp_path: Path) -> None:
    def item(path: str, doc_id: str, doc_type: str) -> InventoryItem:
        return InventoryItem(
            path=path, size=1, sha256="0" * 64, extension=".pdf", status=READABLE, reason=None,
            doc_id=doc_id, document_type=doc_type, revision="unknown", page_count=None,
        )

    items = [item("dpr/notes.pdf", "notes-000000", "OTHER"), item("dpr/schedule_b.pdf", "schedule-000001", "SCHEDULE_B")]
    coverage = {
        "documents": [
            {
                "rule_id": doc_id,
                "eligible": 1,
                "checked": 1,
                "unassessed": 0,
                "reviewed": 0,
                "unreadable_pages": [],
                "units": [{"unit": "document", "ref": None, "status": "read", "claims": 1, "reason": None}],
            }
            for doc_id in ("notes-000000", "schedule-000001")
        ]
    }
    claims = [
        claim("C-1", PdfLocation(page=1, bbox=(0.0, 0.0, 1.0, 1.0)), "notes-000000"),
        claim("C-2", PdfLocation(page=1, bbox=(0.0, 0.0, 1.0, 1.0)), "schedule-000001"),
    ]
    write_json(
        tmp_path / "candidates.json",
        [
            Candidate(rule_id="R-1", family="F-1", claim_ids=["C-1", "C-2"], reason_code="TEST", mode=Mode.REAL).model_dump(mode="json"),
            Candidate(rule_id="R-2", family="F-1", claim_ids=["C-1"], reason_code="TEST", mode=Mode.REAL).model_dump(mode="json"),
        ],
    )
    blocked = _blocked_by_document(tmp_path, claims)
    assert blocked == {"notes-000000": 2, "schedule-000001": 1}

    records, _ = _coverage_rows(coverage, items, blocked)
    by_doc = {record["rule_id"]: record for record in records}
    assert by_doc["notes-000000"]["type_unconfirmed"] is True
    assert by_doc["notes-000000"]["blocked_findings"] == 2
    assert by_doc["schedule-000001"]["type_unconfirmed"] is False
    assert by_doc["schedule-000001"]["blocked_findings"] == 0
