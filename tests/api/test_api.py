"""Contract tests for the C3 API against the frozen OpenAPI document."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import pdfplumber
import pytest
import roadster.api.store as store_module
import yaml
from contracts.models import NotUsefulReason, Review, ReviewStatus
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from openpyxl import load_workbook
from referencing import Registry, Resource
from roadster.api import mock
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.export.model import MACHINE_LINE

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "contracts"


def _load_openapi() -> dict:
    return yaml.safe_load((CONTRACTS / "openapi.yaml").read_text(encoding="utf-8"))


def _registry() -> Registry:
    registry = Registry()
    for path in sorted((CONTRACTS / "schemas").glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8-sig"))
        registry = registry.with_resource(document["$id"], Resource.from_contents(document))
    return registry


OPENAPI = _load_openapi()
REGISTRY = _registry()


@pytest.fixture(autouse=True)
def isolate_findings_artifact(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store_module, "FINDINGS_FILE", tmp_path / "findings.json", raising=False)


def test_pipeline_findings_replace_mock_when_present(tmp_path: Path) -> None:
    findings = [item.model_dump(mode="json") for item in mock.FINDINGS[:2]]
    store_module.FINDINGS_FILE.write_text(json.dumps({"findings": findings}), encoding="utf-8")
    client = TestClient(create_app(store=Store(data_dir=tmp_path)))
    payload = client.get("/api/projects/SYN-PROJECT-01/findings").json()
    validate(payload, component("FindingListResponse"))
    assert payload["total"] == len(findings)
    assert payload["mode"] == "SYNTHETIC"


def test_findings_list_reports_the_run_candidate_count(tmp_path: Path) -> None:
    findings = [item.model_dump(mode="json") for item in mock.FINDINGS[:2]]
    store_module.FINDINGS_FILE.write_text(
        json.dumps({"counts": {"candidates": 74}, "findings": findings}), encoding="utf-8"
    )
    client = TestClient(create_app(store=Store(data_dir=tmp_path)))
    payload = client.get("/api/projects/SYN-PROJECT-01/findings").json()
    validate(payload, component("FindingListResponse"))
    assert payload["candidates"] == 74
    assert payload["total"] == len(findings)


def test_findings_list_candidate_count_is_null_without_a_recorded_run(tmp_path: Path) -> None:
    client = TestClient(create_app(store=Store(data_dir=tmp_path)))
    payload = client.get("/api/projects/SYN-PROJECT-01/findings").json()
    validate(payload, component("FindingListResponse"))
    assert payload["candidates"] is None


def _rewrite(schema: object) -> object:
    """Point relative file refs at the schema's absolute $id so the registry resolves them."""
    if isinstance(schema, dict):
        return {key: _rewrite(value) for key, value in schema.items()}
    if isinstance(schema, list):
        return [_rewrite(item) for item in schema]
    if isinstance(schema, str) and schema.startswith("./schemas/"):
        filename, _, pointer = schema[len("./schemas/") :].partition("#")
        document = json.loads((CONTRACTS / "schemas" / filename).read_text(encoding="utf-8-sig"))
        return f"{document['$id']}#{pointer}"
    return schema


def component(name: str) -> dict:
    """Root schema that carries the OpenAPI components so local pointers resolve."""
    return {
        "$ref": f"#/components/schemas/{name}",
        "components": _rewrite(OPENAPI["components"]),
    }


def core(name: str) -> dict:
    document = json.loads(
        (CONTRACTS / "schemas" / "core.schema.json").read_text(encoding="utf-8-sig")
    )
    return {"$ref": f"#/$defs/{name}", "$defs": document["$defs"]}


def validate(payload: dict, schema: dict) -> None:
    Draft202012Validator(schema, registry=REGISTRY).validate(payload)


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(store=Store(data_dir=tmp_path)))


def test_meta(client: TestClient) -> None:
    response = client.get("/api/meta")
    validate(response.json(), component("ApiMeta"))
    assert response.json()["mode"] == "SYNTHETIC"


def test_projects(client: TestClient) -> None:
    response = client.get("/api/projects")
    assert response.status_code == 200
    payload = response.json()
    validate(payload, component("ProjectListResponse"))
    assert payload["items"]


def test_findings_list_and_filters(client: TestClient) -> None:
    response = client.get("/api/projects/SYN-PROJECT-01/findings")
    assert response.status_code == 200
    payload = response.json()
    validate(payload, component("FindingListResponse"))
    assert payload["total"] == 12
    for item in payload["items"]:
        validate(item, core("Finding"))

    critical = client.get(
        "/api/projects/SYN-PROJECT-01/findings", params={"severity": "CRITICAL"}
    ).json()
    assert critical["items"]
    assert {item["severity"] for item in critical["items"]} == {"CRITICAL"}

    verified = client.get(
        "/api/projects/SYN-PROJECT-01/findings", params={"verdict": "VERIFIED"}
    ).json()
    assert {item["verdict"] for item in verified["items"]} == {"VERIFIED"}

    search = client.get("/api/projects/SYN-PROJECT-01/findings", params={"q": "subgrade"}).json()
    assert search["total"] >= 1


def test_finding_detail_and_unknown(client: TestClient) -> None:
    response = client.get("/api/findings/SYN-F-001")
    assert response.status_code == 200
    validate(response.json(), core("Finding"))
    assert response.json()["values"][0]["normalized_decimal"] == "550.00"

    missing = client.get("/api/findings/SYN-F-999")
    assert missing.status_code == 404
    validate(missing.json(), component("ApiError"))


def test_review_persists_across_app_instances(tmp_path: Path) -> None:
    review = Review(
        finding_id="SYN-F-001",
        officer="officer-syn",
        status=ReviewStatus.NOT_USEFUL,
        reason_code=NotUsefulReason.WRONG_VALUE_READ,
        remarks="Synthetic test review",
        ts=datetime.now(UTC),
    )
    first = TestClient(create_app(store=Store(data_dir=tmp_path)))
    response = first.post("/api/findings/SYN-F-001/review", json=review.model_dump(mode="json"))
    assert response.status_code == 200
    validate(response.json(), component("ReviewResponse"))

    listed = first.get(
        "/api/projects/SYN-PROJECT-01/findings", params={"status": "NOT_USEFUL"}
    ).json()
    assert [item["id"] for item in listed["items"]] == ["SYN-F-001"]

    second = TestClient(create_app(store=Store(data_dir=tmp_path)))
    detail_status = second.get(
        "/api/projects/SYN-PROJECT-01/findings", params={"status": "NOT_USEFUL"}
    ).json()
    assert detail_status["total"] == 1


def test_review_rejects_finding_mismatch(client: TestClient) -> None:
    review = Review(
        finding_id="SYN-F-002",
        officer="officer-syn",
        status=ReviewStatus.CONFIRMED,
        ts=datetime.now(UTC),
    )
    response = client.post("/api/findings/SYN-F-001/review", json=review.model_dump(mode="json"))
    assert response.status_code == 422
    validate(response.json(), component("ApiError"))


def test_evidence_cells_and_crop(client: TestClient) -> None:
    cells = client.get("/api/evidence/SYN-C-021/cells")
    assert cells.status_code == 200
    validate(cells.json(), component("EvidenceCellsResponse"))

    workbook_crop = client.get("/api/evidence/SYN-C-021/crop")
    assert workbook_crop.status_code == 422
    assert workbook_crop.headers["x-roadster-mode"] == "SYNTHETIC"
    validate(workbook_crop.json(), component("ApiError"))
    assert workbook_crop.json()["code"] == "EVIDENCE_PAGE_UNAVAILABLE"
    assert "workbook cell" in workbook_crop.json()["message"]

    crop = client.get("/api/evidence/SYN-C-001/crop")
    assert crop.status_code == 422
    refusal = crop.json()
    validate(refusal, component("ApiError"))
    assert refusal["code"] == "EVIDENCE_PAGE_UNAVAILABLE"
    assert "outside the document" in refusal["message"]


def test_crop_of_an_unknown_claim_is_404(client: TestClient) -> None:
    response = client.get("/api/evidence/SYN-C-NOPE/crop")
    assert response.status_code == 404
    assert response.json()["code"] == "UNKNOWN_CLAIM"


def test_coverage_and_spine(client: TestClient) -> None:
    coverage = client.get("/api/projects/SYN-PROJECT-01/coverage")
    validate(coverage.json(), component("CoverageResponse"))

    spine = client.get("/api/projects/SYN-PROJECT-01/chainage-spine")
    payload = spine.json()
    validate(payload, component("ChainageSpineResponse"))
    assert payload["assets"] and payload["claims"]


def test_unmapped_headers_and_mapping(client: TestClient) -> None:
    listed = client.get("/api/projects/SYN-PROJECT-01/unmapped-headers")
    validate(listed.json(), component("UnmappedHeadersResponse"))
    before = listed.json()["items"]
    assert before

    response = client.post(
        "/api/projects/SYN-PROJECT-01/unmapped-headers/map",
        json={"observed_header": before[0]["observed_header"], "canonical_field": "amount"},
    )
    assert response.status_code == 200
    validate(response.json(), component("HeaderMapResponse"))

    after = client.get("/api/projects/SYN-PROJECT-01/unmapped-headers").json()["items"]
    assert len(after) == len(before) - 1


def test_scoreboard_has_no_unearned_accuracy(client: TestClient, tmp_path, monkeypatch) -> None:
    from roadster.api.routes import assurance

    monkeypatch.setattr(assurance, "DEFAULT_OUT", tmp_path)
    response = client.get("/api/assurance/scoreboard")
    payload = response.json()
    validate(payload, component("ScoreboardResponse"))
    assert payload["accuracy"] is None
    assert payload["run_id"] is None


def test_rules_and_restore(client: TestClient) -> None:
    listed = client.get("/api/rules")
    validate(listed.json(), component("RuleListResponse"))

    restored = client.post("/api/rules/RC-04/restore")
    assert restored.status_code == 200
    validate(restored.json(), component("RuleRestoreResponse"))


def test_jobs_stub(client: TestClient) -> None:
    accepted = client.post("/api/projects/SYN-PROJECT-01/import", json={"synthetic_seed": 7})
    assert accepted.status_code == 202
    validate(accepted.json(), component("JobAccepted"))

    job = client.get(f"/api/jobs/{accepted.json()['job_id']}")
    validate(job.json(), component("JobResponse"))


def test_import_requires_exactly_one_source(client: TestClient) -> None:
    response = client.post("/api/projects/SYN-PROJECT-01/import", json={})
    assert response.status_code == 422
    validate(response.json(), component("ApiError"))


def test_letter_export_is_a_pdf_marked_for_review(client: TestClient) -> None:
    response = client.get("/api/projects/SYN-PROJECT-01/export", params={"kind": "letter"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["x-roadster-mode"] == "SYNTHETIC"
    assert response.headers["content-disposition"].endswith('SYN-DPR-001-letter.pdf"')
    assert response.content.startswith(b"%PDF-")
    text = "\n".join(page.extract_text() or "" for page in pdfplumber.open(BytesIO(response.content)).pages)
    assert MACHINE_LINE in text
    assert "SYN-F-001" in text
    assert "SYNTHETIC" in text


def test_workbook_export_is_an_xlsx_with_the_findings(client: TestClient) -> None:
    response = client.get("/api/projects/SYN-PROJECT-01/export", params={"kind": "workbook"})
    assert response.status_code == 200
    assert response.headers["content-type"].endswith("spreadsheetml.sheet")
    assert response.headers["content-disposition"].endswith('SYN-DPR-001-workbook.xlsx"')
    sheet = load_workbook(BytesIO(response.content))["Findings"]
    assert sheet["A1"].value == MACHINE_LINE
    assert sheet["A8"].value == "SYN-F-001"
    assert sheet["D8"].value == "CRITICAL"
    assert sheet["M8"].value == "OPEN"


def test_cors_allows_local_ui(client: TestClient) -> None:
    response = client.options(
        "/api/projects",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
