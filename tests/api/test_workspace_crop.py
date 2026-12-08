"""Evidence crops for workspace findings: rendered from the package page, or refused with a reason.

Uses only the synthetic seed-0 package, zipped at test time.
"""

from __future__ import annotations

import io
import time
import zipfile

import pytest
from fastapi.testclient import TestClient
from roadster import REPO_ROOT
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.workspace.crop import UNAVAILABLE, render_crop
from roadster.workspace.errors import WorkspaceError

SEED = REPO_ROOT / "fixtures" / "synthetic" / "seed-0"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PROJECT = "crop-ws-1"


def test_render_crop_draws_the_cited_region_as_png() -> None:
    png = render_crop(SEED / "schedules" / "schedule_b.pdf", 1, (20.0, 40.0, 300.0, 120.0))
    assert png.startswith(PNG_SIGNATURE)


def test_render_crop_refuses_a_page_outside_the_document() -> None:
    with pytest.raises(WorkspaceError) as refused:
        render_crop(SEED / "schedules" / "schedule_b.pdf", 999, (20.0, 40.0, 300.0, 120.0))
    assert refused.value.code == UNAVAILABLE
    assert "outside the document" in refused.value.message


def test_render_crop_refuses_a_missing_source() -> None:
    with pytest.raises(WorkspaceError) as refused:
        render_crop(SEED / "missing.pdf", 1, (0.0, 0.0, 10.0, 10.0))
    assert refused.value.code == UNAVAILABLE


def test_render_crop_refuses_an_empty_region() -> None:
    with pytest.raises(WorkspaceError) as refused:
        render_crop(SEED / "schedules" / "schedule_b.pdf", 1, (50.0, 50.0, 50.0, 90.0))
    assert refused.value.code == UNAVAILABLE


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> TestClient:
    tmp = tmp_path_factory.mktemp("crop")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(SEED.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(SEED).as_posix())
    app_client = TestClient(create_app(store=Store(data_dir=tmp / "data")))
    app_client.post(
        "/api/projects",
        json={"id": PROJECT, "code": "CROP-1", "mode": "SYNTHETIC", "bid_date": None, "chainage_limits_m": None},
    )
    upload = app_client.post(
        f"/api/projects/{PROJECT}/package",
        files={"file": ("pkg.zip", buffer.getvalue(), "application/zip")},
    )
    assert upload.status_code == 201, upload.text
    job = app_client.post(f"/api/projects/{PROJECT}/run").json()["job_id"]
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        state = app_client.get(f"/api/jobs/{job}").json()
        if state["status"] in ("COMPLETED", "FAILED"):
            break
        time.sleep(0.5)
    assert state["status"] == "COMPLETED", state
    return app_client


def test_workspace_finding_has_a_page_crop(client: TestClient) -> None:
    findings = client.get(f"/api/projects/{PROJECT}/findings").json()["items"]
    assert findings
    crops = []
    for finding in findings:
        for value in finding["values"]:
            response = client.get(f"/api/evidence/{value['claim_id']}/crop")
            if response.status_code == 200:
                crops.append(response)
                break
        if len(crops) >= 1:
            break
    assert crops, "no finding has a renderable page crop"
    assert crops[0].headers["content-type"] == "image/png"
    assert crops[0].content.startswith(PNG_SIGNATURE)


def test_workbook_evidence_is_refused_with_its_reason(client: TestClient) -> None:
    claims = client.get(f"/api/projects/{PROJECT}/chainage-spine").json()["claims"]
    workbook = [claim for claim in claims if claim["anchor"]["location"].get("sheet")]
    assert workbook
    response = client.get(f"/api/evidence/{workbook[0]['id']}/crop")
    assert response.status_code == 422
    assert response.json()["code"] == UNAVAILABLE
    assert "workbook cell" in response.json()["message"]


def test_unknown_claim_is_still_not_found(client: TestClient) -> None:
    response = client.get("/api/evidence/no-such-claim/crop")
    assert response.status_code == 404
    assert response.json()["code"] == "UNKNOWN_CLAIM"
