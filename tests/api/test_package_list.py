"""The stored package is served after upload: each file with its effective type, sha256, size and page count."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

import pypdfium2 as pdfium
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.workspace.limits import PackageLimits

PROJECT = "pkg-list-test"
NEW_PROJECT = {"id": PROJECT, "code": "PL-TEST-01", "mode": "REAL", "bid_date": None, "chainage_limits_m": None}
LIMITS = PackageLimits(max_upload_bytes=50 * 1024 * 1024, max_entries=10, max_unpacked_bytes=8 * 1024 * 1024, max_ratio=200)
NOTES = b"%PDF-1.4 synthetic notes"
SCHEDULE = b"%PDF-1.4 synthetic schedule"


def _zip_bytes(members: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members:
            archive.writestr(name, data)
    return buffer.getvalue()


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(store=Store(data_dir=tmp_path / "data"), limits=LIMITS))


def _upload(client: TestClient, members: list[tuple[str, bytes]]) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(
        f"/api/projects/{PROJECT}/package",
        files={"file": ("p.zip", _zip_bytes(members), "application/zip")},
    )
    assert response.status_code == 201


def _file(payload: dict, relative: str) -> dict:
    return next(item for item in payload["files"] if item["path"] == relative)


def _pdf_bytes(pages: int) -> bytes:
    document = pdfium.PdfDocument.new()
    for _ in range(pages):
        document.new_page(612, 792)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_no_package_is_404_no_package(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.get(f"/api/projects/{PROJECT}/package")
    assert response.status_code == 404
    assert response.json()["code"] == "NO_PACKAGE"


def test_an_unknown_project_is_404(tmp_path: Path) -> None:
    response = _client(tmp_path).get("/api/projects/no-such-project/package")
    assert response.status_code == 404


def test_the_stored_package_lists_each_file_with_its_sha256_and_size(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _upload(client, [("dpr/notes.pdf", NOTES), ("dpr/schedule_b.pdf", SCHEDULE)])

    response = client.get(f"/api/projects/{PROJECT}/package")
    assert response.status_code == 200
    payload = response.json()
    assert payload["project_id"] == PROJECT
    assert payload["mode"] == "REAL"
    assert payload["source"] == "ZIP"
    notes = _file(payload, "dpr/notes.pdf")
    assert notes["sha256"] == hashlib.sha256(NOTES).hexdigest()
    assert notes["size"] == len(NOTES)
    assert notes["status"] == "READABLE"
    assert notes["document_type"] == "OTHER"
    assert notes["page_count"] is None
    assert notes["type_confirmed"] is False
    assert _file(payload, "dpr/schedule_b.pdf")["document_type"] == "SCHEDULE_B"


def test_a_page_count_declared_inside_the_package_is_ignored(tmp_path: Path) -> None:
    """PLAN D-51: the package's own manifest cannot set a page count; the PDF is measured."""
    client = _client(tmp_path)
    declared = {"documents": [{"path": "dpr/notes.pdf", "pages": 3}]}
    _upload(
        client,
        [("manifest.json", json.dumps(declared).encode()), ("dpr/notes.pdf", NOTES)],
    )

    payload = client.get(f"/api/projects/{PROJECT}/package").json()
    assert _file(payload, "dpr/notes.pdf")["page_count"] is None
    assert _file(payload, "manifest.json")["status"] == "PACKAGE_MANIFEST"


def test_a_pdf_page_count_is_measured_at_ingest_and_a_workbook_has_none(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _upload(client, [("dpr/report.pdf", _pdf_bytes(2)), ("dpr/costs.xlsx", b"synthetic workbook")])

    payload = client.get(f"/api/projects/{PROJECT}/package").json()
    assert _file(payload, "dpr/report.pdf")["page_count"] == 2
    assert _file(payload, "dpr/costs.xlsx")["page_count"] is None


def test_a_confirmed_type_is_the_effective_type_after_a_reload(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _upload(client, [("dpr/notes.pdf", NOTES), ("dpr/schedule_b.pdf", SCHEDULE)])
    confirm = client.put(
        f"/api/projects/{PROJECT}/package/files/dpr/notes.pdf/type", json={"type": "REPORT"}
    )
    assert confirm.status_code == 200
    assert confirm.json()["type_confirmed"] is True

    reloaded = TestClient(create_app(store=Store(data_dir=tmp_path / "data"), limits=LIMITS))
    payload = reloaded.get(f"/api/projects/{PROJECT}/package").json()
    notes = _file(payload, "dpr/notes.pdf")
    assert notes["document_type"] == "REPORT"
    assert notes["type_confirmed"] is True
    schedule = _file(payload, "dpr/schedule_b.pdf")
    assert schedule["document_type"] == "SCHEDULE_B"
    assert schedule["type_confirmed"] is False
