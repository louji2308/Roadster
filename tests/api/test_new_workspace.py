"""A workspace created in the UI has no recorded run, so the API must not show demo data for it."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
import roadster.api.store as store_module
from fastapi.testclient import TestClient
from roadster.api.app import DEMO_PROJECT_ID, create_app
from roadster.api.store import Store

NEW_PROJECT = {
    "id": "workspace-test-new",
    "code": "NP-TEST-01",
    "mode": "SYNTHETIC",
    "bid_date": None,
    "chainage_limits_m": None,
}


@pytest.fixture(autouse=True)
def isolate_findings_artifact(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store_module, "FINDINGS_FILE", tmp_path / "findings.json", raising=False)


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(store=Store(data_dir=tmp_path)))


def _wait(client: TestClient, job_id: str) -> dict:
    deadline = time.monotonic() + 60
    while True:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("COMPLETED", "FAILED") or time.monotonic() > deadline:
            return job
        time.sleep(0.05)


def test_new_workspace_is_listed_beside_the_demo(client: TestClient) -> None:
    assert client.post("/api/projects", json=NEW_PROJECT).status_code == 201
    codes = [item["code"] for item in client.get("/api/projects").json()["items"]]
    assert codes == ["SYN-DPR-001", "NP-TEST-01"]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/findings"),
        ("GET", "/coverage"),
        ("GET", "/chainage-spine"),
        ("GET", "/unmapped-headers"),
        ("GET", "/export?kind=letter"),
        ("GET", "/export?kind=workbook"),
    ],
)
def test_new_workspace_without_run_shows_not_run_not_demo_data(
    client: TestClient, method: str, path: str
) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.request(method, f"/api/projects/{NEW_PROJECT['id']}{path}")
    assert response.status_code == 409
    assert response.json()["code"] == "NOT_RUN"


def test_demo_workspace_keeps_its_recorded_run(client: TestClient) -> None:
    findings = client.get(f"/api/projects/{DEMO_PROJECT_ID}/findings").json()
    assert findings["total"] > 0
    assert client.get(f"/api/projects/{DEMO_PROJECT_ID}/coverage").status_code == 200


def test_header_mapping_is_refused_without_a_run(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/unmapped-headers/map",
        json={"observed_header": "Chainage (km)", "canonical_field": "chainage_m"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "NOT_RUN"


def test_import_rejects_a_missing_local_folder(client: TestClient, tmp_path: Path) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/import",
        json={"local_path": str(tmp_path / "missing")},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "PATH_NOT_FOUND"


def test_import_of_an_empty_folder_fails_honestly(client: TestClient, tmp_path: Path) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    empty = tmp_path / "empty"
    empty.mkdir()
    response = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/import",
        json={"local_path": str(empty)},
    )
    assert response.status_code == 202
    job = _wait(client, response.json()["job_id"])
    assert job["status"] == "FAILED"
    assert job["error"]["code"] == "PACKAGE_EMPTY"


def test_import_of_a_synthetic_seed_fails_for_a_new_workspace(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(
        f"/api/projects/{NEW_PROJECT['id']}/import", json={"synthetic_seed": 7}
    )
    assert response.status_code == 202
    assert _wait(client, response.json()["job_id"])["status"] == "FAILED"


def test_run_of_a_new_workspace_without_a_package_fails_honestly(client: TestClient) -> None:
    client.post("/api/projects", json=NEW_PROJECT)
    response = client.post(f"/api/projects/{NEW_PROJECT['id']}/run")
    assert response.status_code == 202
    job = _wait(client, response.json()["job_id"])
    assert job["status"] == "FAILED"
    assert job["error"]["code"] == "NO_PACKAGE"


def test_demo_run_says_it_is_not_built(client: TestClient) -> None:
    response = client.post(f"/api/projects/{DEMO_PROJECT_ID}/run")
    assert response.status_code == 202
    job = _wait(client, response.json()["job_id"])
    assert job["status"] == "FAILED"
    assert job["error"]["code"] == "DEMO_RUN_NOT_BUILT"


def test_demo_import_says_it_is_not_built(client: TestClient) -> None:
    response = client.post(
        f"/api/projects/{DEMO_PROJECT_ID}/import", json={"synthetic_seed": 0}
    )
    assert response.status_code == 202
    job = _wait(client, response.json()["job_id"])
    assert job["status"] == "FAILED"
    assert job["error"]["code"] == "DEMO_IMPORT_NOT_BUILT"
