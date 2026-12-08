"""A workspace's upload, real run, crops and exports, end to end on synthetic packages only.

The base package is the committed synthetic seed 0, zipped here. The variant changes one line
amount in its cost workbook (and that document's digest in the manifest), which the real pipeline
reports as an extra arithmetic finding. The two runs are made once and shared by the tests.
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import time
import zipfile
from collections.abc import Iterator
from pathlib import Path

import openpyxl
import pdfplumber
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.export.model import MACHINE_LINE
from roadster.workspace import run as workspace_run
from roadster.workspace.crop import HIGHLIGHT
from roadster.workspace.packages import CROP_DIR, RUN_DIR

SEED = Path(__file__).resolve().parents[2] / "fixtures" / "synthetic" / "seed-0"
BASE = "WS-RUN-BASE"
VARIANT = "WS-RUN-VARIANT"


def _zip(root: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(root).as_posix())
    return buffer.getvalue()


def _variant(target: Path) -> Path:
    shutil.copytree(SEED, target)
    workbook = target / "workbooks" / "cost_workbook.xlsx"
    book = openpyxl.load_workbook(workbook)
    book["Items"]["I6"].value = 4000000
    book.save(workbook)
    manifest_path = target / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    digest = hashlib.sha256(workbook.read_bytes()).hexdigest()
    for entry in manifest["documents"]:
        if entry["path"].endswith("cost_workbook.xlsx"):
            entry["sha256"] = digest
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return target


def _create(client: TestClient, project_id: str) -> None:
    created = client.post(
        "/api/projects",
        json={"id": project_id, "code": project_id, "mode": "SYNTHETIC", "bid_date": None, "chainage_limits_m": None},
    )
    assert created.status_code == 201


def _upload_and_run(client: TestClient, project_id: str, package: Path) -> dict:
    uploaded = client.post(
        f"/api/projects/{project_id}/package",
        files={"file": ("package.zip", _zip(package), "application/zip")},
    )
    assert uploaded.status_code == 201, uploaded.text
    job_id = client.post(f"/api/projects/{project_id}/run").json()["job_id"]
    deadline = time.monotonic() + 300
    while True:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("COMPLETED", "FAILED") or time.monotonic() > deadline:
            return job
        time.sleep(0.2)


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    root = tmp_path_factory.mktemp("workspace-run")
    api = TestClient(create_app(store=Store(data_dir=root / "data")))
    _create(api, BASE)
    _create(api, VARIANT)
    assert _upload_and_run(api, BASE, SEED)["status"] == "COMPLETED"
    assert _upload_and_run(api, VARIANT, _variant(root / "variant"))["status"] == "COMPLETED"
    yield api


def _findings(client: TestClient, project_id: str) -> list[dict]:
    response = client.get(f"/api/projects/{project_id}/findings")
    assert response.status_code == 200
    return response.json()["items"]


def test_findings_come_from_the_workspace_own_run(client: TestClient) -> None:
    items = _findings(client, BASE)
    assert items
    assert all("~" in item["id"] for item in items)
    assert not {item["id"] for item in items} & {"SYN-F-001", "SYN-F-002"}


def test_two_packages_that_differ_in_a_value_give_different_findings(client: TestClient) -> None:
    def key(item: dict) -> tuple:
        return (item["rule_id"], item["verdict"], item["severity"], tuple(v["literal"] for v in item["values"]))

    base = sorted(key(item) for item in _findings(client, BASE))
    variant = sorted(key(item) for item in _findings(client, VARIANT))
    assert base != variant
    added = [item for item in variant if item not in base]
    assert ("ARITH-LINE-AMOUNT", "CONFLICT", "MAJOR", ("4000000", "486")) in added


def test_an_evidence_crop_is_the_real_cited_page_region(client: TestClient) -> None:
    claims = client.get(f"/api/projects/{BASE}/chainage-spine").json()["claims"]
    rendered = []
    refused = []
    for claim in claims:
        response = client.get(f"/api/evidence/{claim['id']}/crop")
        if response.status_code == 200:
            rendered.append(response)
        else:
            assert response.status_code == 422
            assert response.json()["code"] == "EVIDENCE_PAGE_UNAVAILABLE"
            assert response.json()["message"]
            refused.append(response.json()["code"])
        if len(rendered) >= 3:
            break
    assert rendered, f"no claim rendered; refusals: {sorted(set(refused))}"
    png = rendered[0]
    assert png.headers["content-type"] == "image/png"
    assert png.headers["x-roadster-mode"] == "SYNTHETIC"
    image = Image.open(io.BytesIO(png.content))
    assert image.format == "PNG"
    assert image.width > 20 and image.height > 10
    colours = image.convert("RGB").getcolors(maxcolors=1 << 24) or []
    assert any(colour == HIGHLIGHT for _count, colour in colours)


def test_crop_is_cached_in_the_run_folder(client: TestClient) -> None:
    run = client.app.state.store.workspace_dir(BASE) / RUN_DIR / CROP_DIR  # type: ignore[attr-defined]
    claims = client.get(f"/api/projects/{BASE}/chainage-spine").json()["claims"]
    for claim in claims:
        first = client.get(f"/api/evidence/{claim['id']}/crop")
        if first.status_code == 200:
            cached = sorted(run.glob("*.png"))
            assert cached
            assert client.get(f"/api/evidence/{claim['id']}/crop").content == first.content
            assert sorted(run.glob("*.png")) == cached
            return
    pytest.fail("no claim rendered a crop to cache")


def test_letter_export_lists_the_workspace_findings(client: TestClient) -> None:
    response = client.get(f"/api/projects/{BASE}/export", params={"kind": "letter"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    with pdfplumber.open(io.BytesIO(response.content)) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    assert MACHINE_LINE in text
    for item in _findings(client, BASE)[:5]:
        assert item["id"] in text


def test_workbook_export_lists_the_workspace_findings(client: TestClient) -> None:
    response = client.get(f"/api/projects/{BASE}/export", params={"kind": "workbook"})
    assert response.status_code == 200
    assert response.headers["content-type"].endswith("spreadsheetml.sheet")
    book = openpyxl.load_workbook(io.BytesIO(response.content))
    sheet = book["Findings"]
    assert sheet["A1"].value == MACHINE_LINE
    ids = {sheet.cell(row, 1).value for row in range(1, sheet.max_row + 1)}
    assert {item["id"] for item in _findings(client, BASE)} <= ids
    assert not {"SYN-F-001", "SYN-F-002"} & ids


def test_workspace_with_a_new_package_forgets_its_run(client: TestClient) -> None:
    project = "WS-RUN-REPLACED"
    _create(client, project)
    assert _upload_and_run(client, project, SEED)["status"] == "COMPLETED"
    assert _findings(client, project)
    uploaded = client.post(
        f"/api/projects/{project}/package",
        files={"file": ("package.zip", _zip(SEED), "application/zip")},
    )
    assert uploaded.status_code == 201
    response = client.get(f"/api/projects/{project}/findings")
    assert response.status_code == 409
    assert response.json()["code"] == "NOT_RUN"


def test_a_failed_pipeline_run_reports_its_stage_and_nothing_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_pipeline(**_: object):  # type: ignore[no-untyped-def]
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(workspace_run, "run_pipeline", broken_pipeline)
    api = TestClient(create_app(store=Store(data_dir=tmp_path / "data")))
    _create(api, "WS-RUN-BROKEN")
    job = _upload_and_run(api, "WS-RUN-BROKEN", SEED)
    assert job["status"] == "FAILED"
    assert job["error"]["code"] == "PIPELINE_ERROR"
    assert "the pipeline stopped during ingest" in job["error"]["message"]
    coverage = api.get("/api/projects/WS-RUN-BROKEN/coverage")
    assert coverage.status_code == 409
    assert coverage.json()["code"] == "RUN_FAILED"
    export = api.get("/api/projects/WS-RUN-BROKEN/export", params={"kind": "letter"})
    assert export.status_code == 409
    assert export.json()["code"] == "RUN_FAILED"
