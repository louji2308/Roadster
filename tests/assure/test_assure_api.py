import json

from contracts.models import ScoreboardResponse
from fastapi import FastAPI
from fastapi.testclient import TestClient
from roadster import REPO_ROOT
from roadster.api.routes import assurance
from roadster.api.routes.assurance import router
from roadster.assure.runner import run_assurance
from roadster.assure.scoreboard import contract_view

MANIFEST = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_detail_route_reports_not_run_without_artifact(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(assurance, "DEFAULT_OUT", tmp_path / "missing")
    response = _client().get("/api/assurance/detail")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not run"
    assert body["accuracy"] is None
    assert body["accuracy_state"] == "UNSCORED"
    assert response.headers["X-Roadster-Mode"] == "SYNTHETIC"


def test_detail_route_flags_unverifiable_artifact_as_invalid(tmp_path, monkeypatch) -> None:
    (tmp_path / "scoreboard.json").write_text(
        '{"mode": "SYNTHETIC", "status": "scored", "run_id": "run-x"}', encoding="utf-8"
    )
    monkeypatch.setattr(assurance, "DEFAULT_OUT", tmp_path)
    body = _client().get("/api/assurance/detail").json()
    assert body["accuracy_state"] == "INVALID_ARTIFACT"
    assert body["run_id"] is None and body["accuracy"] is None


def test_contract_view_validates_for_not_run(tmp_path) -> None:
    run_assurance(
        findings=tmp_path / "absent.json",
        extraction=tmp_path / "absent-extraction.json",
        out=tmp_path / "out",
    )
    detail = json.loads((tmp_path / "out" / "scoreboard.json").read_text(encoding="utf-8"))
    view = contract_view(detail)
    assert set(view) == {"mode", "run_id", "accuracy", "coverage"}
    assert view["accuracy"] is None and view["run_id"] is None
    ScoreboardResponse.model_validate(view)


def test_contract_view_validates_for_scored_run(tmp_path) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    index = {a["id"]: a for a in manifest["anchors"]}
    findings = [
        {
            "id": f"F-{d['id']}",
            "family": d["family"],
            "verdict": "CONFLICT",
            "evidence_pair": [
                {
                    "doc_id": index[d["anchor_ids"][0]]["doc_id"],
                    "location": index[d["anchor_ids"][0]]["location"],
                }
            ],
        }
        for d in manifest["defects"]
        if not d["must_stay_silent"]
    ]
    path = tmp_path / "findings.json"
    path.write_text(json.dumps(findings), encoding="utf-8")
    run_assurance(findings=path, extraction=tmp_path / "none.json", out=tmp_path / "out")
    detail = json.loads((tmp_path / "out" / "scoreboard.json").read_text(encoding="utf-8"))
    view = contract_view(detail)
    assert view["accuracy"]["recall"] == 1.0
    assert set(view["accuracy"]) == {
        "sample_size",
        "precision",
        "recall",
        "false_positives",
        "false_negatives",
    }
    ScoreboardResponse.model_validate(view)
