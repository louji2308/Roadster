"""Workspace packages: zip safety, no-run and failed-run answers, and deployed-mode refusals.

Only synthetic packages are built here. No pipeline run is started, so these tests stay fast.
"""

from __future__ import annotations

import io
import os
import time
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.workspace.errors import WorkspaceError
from roadster.workspace.limits import PackageLimits
from roadster.workspace.safety import clean_relative, extract_zip

NEW_PROJECT = {
    "id": "workspace-package-test",
    "code": "WP-TEST-01",
    "mode": "SYNTHETIC",
    "bid_date": None,
    "chainage_limits_m": None,
}
LIMITS = PackageLimits(max_upload_bytes=50 * 1024 * 1024, max_entries=3, max_unpacked_bytes=8 * 1024 * 1024, max_ratio=200)


def _zip_bytes(members: list[tuple[str, bytes]], *, compress: int = zipfile.ZIP_DEFLATED) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compress) as archive:
        for name, data in members:
            archive.writestr(name, data)
    return buffer.getvalue()


def _symlink_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        info = zipfile.ZipInfo("link.pdf")
        info.external_attr = (0o120777 & 0xFFFF) << 16
        archive.writestr(info, "schedules/schedule_b.pdf")
    return buffer.getvalue()


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(store=Store(data_dir=tmp_path / "data"), limits=LIMITS))


def _extract(tmp_path: Path, payload: bytes) -> None:
    archive = tmp_path / "upload.zip"
    archive.write_bytes(payload)
    extract_zip(archive, tmp_path / "out", LIMITS)


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("../escape.pdf", "ZIP_PATH_TRAVERSAL"),
        ("a/../../escape.pdf", "ZIP_PATH_TRAVERSAL"),
        ("/etc/passwd.pdf", "ZIP_ABSOLUTE_PATH"),
        ("C:/Windows/x.pdf", "ZIP_ABSOLUTE_PATH"),
        ("CON.pdf", "ZIP_DEVICE_NAME"),
        ("reports/nul.xlsx", "ZIP_DEVICE_NAME"),
    ],
)
def test_zip_refuses_unsafe_member_names(tmp_path: Path, name: str, code: str) -> None:
    with pytest.raises(WorkspaceError) as refused:
        _extract(tmp_path, _zip_bytes([(name, b"x")]))
    assert refused.value.code == code
    assert not (tmp_path / "escape.pdf").exists()


def test_zip_refuses_symbolic_links(tmp_path: Path) -> None:
    with pytest.raises(WorkspaceError) as refused:
        _extract(tmp_path, _symlink_zip())
    assert refused.value.code == "ZIP_SYMLINK"


def test_zip_refuses_too_many_entries(tmp_path: Path) -> None:
    members = [(f"f{index}.txt", b"x") for index in range(4)]
    with pytest.raises(WorkspaceError) as refused:
        _extract(tmp_path, _zip_bytes(members))
    assert refused.value.code == "ZIP_TOO_MANY_ENTRIES"


def test_zip_refuses_a_compression_bomb(tmp_path: Path) -> None:
    bomb = _zip_bytes([("bomb.pdf", b"\0" * (32 * 1024 * 1024))])
    archive = tmp_path / "bomb.zip"
    archive.write_bytes(bomb)
    roomy = PackageLimits(max_entries=3, max_unpacked_bytes=100 * 1024 * 1024, max_ratio=200)
    with pytest.raises(WorkspaceError) as refused:
        extract_zip(archive, tmp_path / "out", roomy)
    assert refused.value.code == "ZIP_COMPRESSION_RATIO"


def test_zip_refuses_more_unpacked_bytes_than_allowed(tmp_path: Path) -> None:
    noise = os.urandom(9 * 1024 * 1024)
    with pytest.raises(WorkspaceError) as refused:
        _extract(tmp_path, _zip_bytes([("big.pdf", noise)], compress=zipfile.ZIP_STORED))
    assert refused.value.code == "ZIP_TOO_LARGE"


def test_clean_relative_keeps_plain_names() -> None:
    kept = clean_relative("schedules/schedule_b.pdf", "ZIP")
    assert kept is not None and kept.as_posix() == "schedules/schedule_b.pdf"
    assert clean_relative("./", "ZIP") is None


def test_upload_refusal_is_a_422_with_its_code(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/package",
        files={"file": ("p.zip", _zip_bytes([("../x.pdf", b"x")]), "application/zip")},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "ZIP_PATH_TRAVERSAL"


def test_upload_of_a_non_zip_is_refused(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/package",
        files={"file": ("p.zip", b"not a zip", "application/zip")},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "NOT_A_ZIP"


def test_workspace_without_run_answers_not_run(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.get(f"/api/projects/{NEW_PROJECT['id']}/coverage")
    assert response.status_code == 409
    assert response.json()["code"] == "NOT_RUN"


def _wait(client: TestClient, job_id: str) -> dict:
    deadline = time.monotonic() + 60
    while True:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("COMPLETED", "FAILED") or time.monotonic() > deadline:
            return job
        time.sleep(0.05)


def test_run_with_only_unreadable_files_fails_with_a_reason(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    zipped = _zip_bytes([("notes.txt", b"hello"), ("sheet.xls", b"binary")])
    upload = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/package",
        files={"file": ("p.zip", zipped, "application/zip")},
    )
    assert upload.status_code == 201
    assert upload.json()["readable"] == 0
    assert upload.json()["not_read"] == 2
    job = _wait(client, client.post(f"/api/projects/{NEW_PROJECT['id']}/run").json()["job_id"])
    assert job["status"] == "FAILED"
    assert job["error"]["code"] == "NO_READABLE_DOCUMENTS"
    coverage = client.get(f"/api/projects/{NEW_PROJECT['id']}/coverage")
    assert coverage.status_code == 409
    assert coverage.json()["code"] == "RUN_FAILED"
    assert "the pipeline reads" in coverage.json()["message"]


def test_deployed_mode_refuses_upload_and_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.setenv("ROADSTER_MODE", "SYNTHETIC")
    monkeypatch.delenv("ROADSTER_PRIVATE", raising=False)
    monkeypatch.setenv("ROADSTER_DATA_DIR", str(tmp_path / "state"))
    client = TestClient(create_app(store=Store(data_dir=tmp_path / "state"), limits=LIMITS))
    response = client.post(
        "/api/projects/SYN-PROJECT-01/package",
        files={"file": ("p.zip", _zip_bytes([("a.txt", b"x")]), "application/zip")},
    )
    assert response.status_code == 403
    assert response.json()["code"] == "DEPLOY_READ_ONLY"
    run = client.post("/api/projects/SYN-PROJECT-01/run")
    assert run.status_code == 403
    assert run.json()["code"] == "DEPLOY_READ_ONLY"


def test_deployed_mode_serves_demo_exports_and_refuses_a_missing_crop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.setenv("ROADSTER_MODE", "SYNTHETIC")
    monkeypatch.delenv("ROADSTER_PRIVATE", raising=False)
    monkeypatch.setenv("ROADSTER_DATA_DIR", str(tmp_path / "state"))
    client = TestClient(create_app(store=Store(data_dir=tmp_path / "state"), limits=LIMITS))
    letter = client.get("/api/projects/SYN-PROJECT-01/export", params={"kind": "letter"})
    assert letter.status_code == 200
    assert letter.headers["content-type"] == "application/pdf"
    assert letter.content.startswith(b"%PDF-")
    workbook = client.get("/api/projects/SYN-PROJECT-01/export", params={"kind": "workbook"})
    assert workbook.status_code == 200
    assert workbook.content.startswith(b"PK")
    crop = client.get("/api/evidence/SYN-C-001/crop")
    assert crop.status_code == 422
    assert crop.json()["code"] == "EVIDENCE_PAGE_UNAVAILABLE"
    imported = client.post(
        "/api/projects/SYN-PROJECT-01/import", json={"local_path": str(tmp_path)}
    )
    assert imported.status_code == 403
    assert imported.json()["code"] == "DEPLOY_READ_ONLY"
