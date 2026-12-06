import json

import pytest
from fastapi.testclient import TestClient
from roadster import REPO_ROOT
from roadster.api.app import create_app
from roadster.api.routes import assurance
from roadster.assure.runner import run_assurance
from roadster.assure.state import INVALID_ARTIFACT, SCORED, STALE, UNDEFINED, UNSCORED

MANIFEST = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"


def _findings_for_manifest(manifest: dict) -> list[dict]:
    index = {a["id"]: a for a in manifest["anchors"]}
    return [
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


@pytest.fixture
def layout(tmp_path, monkeypatch):
    paths = {
        "out": tmp_path / "out",
        "findings": tmp_path / "findings.json",
        "manifest": tmp_path / "manifest.json",
        "extraction": tmp_path / "absent-extraction.json",
    }
    paths["manifest"].write_bytes(MANIFEST.read_bytes())
    monkeypatch.setattr(assurance, "DEFAULT_OUT", paths["out"])
    monkeypatch.setattr(assurance, "DEFAULT_FINDINGS", paths["findings"])
    monkeypatch.setattr(assurance, "DEFAULT_MANIFEST", paths["manifest"])
    return paths


def _recorded_findings(layout: dict) -> list[dict]:
    manifest = json.loads(layout["manifest"].read_text(encoding="utf-8"))
    return _findings_for_manifest(manifest)


def _record(layout: dict, findings: list[dict] | None) -> None:
    if findings is not None:
        layout["findings"].write_text(json.dumps(findings), encoding="utf-8")
    run_assurance(
        findings=layout["findings"],
        manifest=layout["manifest"],
        extraction=layout["extraction"],
        out=layout["out"],
    )


def _get(client: TestClient) -> tuple[dict, dict]:
    return client.get("/api/assurance/detail").json(), client.get(
        "/api/assurance/scoreboard"
    ).json()


def test_state_unscored_without_run_file(layout) -> None:
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == UNSCORED
    assert detail["run_id"] is None and contract["run_id"] is None
    assert contract["accuracy"] is None


def test_state_unscored_when_run_has_no_findings(layout) -> None:
    _record(layout, None)
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == UNSCORED
    assert detail["status"] == "not run"
    assert contract["run_id"] is None and contract["accuracy"] is None


def test_state_scored_from_recorded_run(layout) -> None:
    _record(layout, _recorded_findings(layout))
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == SCORED
    assert detail["run_id"] == contract["run_id"] and detail["run_id"].startswith("run-")
    assert contract["accuracy"]["recall"] == detail["accuracy"]["recall"]


def test_state_undefined_when_a_denominator_is_zero(layout) -> None:
    _record(layout, [])
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == UNDEFINED
    assert detail["accuracy"]["precision"] is None
    assert detail["accuracy"]["false_negatives"] > 0
    assert detail["run_id"] == contract["run_id"]
    assert contract["accuracy"] is None


def test_state_stale_when_findings_hash_changes(layout) -> None:
    findings = _recorded_findings(layout)
    _record(layout, findings)
    layout["findings"].write_text(json.dumps(findings[:-1]), encoding="utf-8")
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == STALE
    assert detail["run_id"] == contract["run_id"] and detail["run_id"] is not None
    assert contract["accuracy"] is None


def test_state_stale_when_manifest_hash_changes(layout) -> None:
    _record(layout, _recorded_findings(layout))
    layout["manifest"].write_bytes(layout["manifest"].read_bytes() + b"\n")
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == STALE
    assert contract["accuracy"] is None


def test_state_invalid_when_run_file_is_corrupt(layout) -> None:
    _record(layout, _recorded_findings(layout))
    (layout["out"] / assurance.SCOREBOARD_FILE).write_text("{not json", encoding="utf-8")
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == INVALID_ARTIFACT
    assert detail["run_id"] is None and contract["run_id"] is None
    assert contract["accuracy"] is None


def test_state_invalid_when_run_file_fails_schema(layout) -> None:
    _record(layout, _recorded_findings(layout))
    run_path = layout["out"] / assurance.SCOREBOARD_FILE
    run = json.loads(run_path.read_text(encoding="utf-8"))
    del run["accuracy"]["recall"]
    run_path.write_text(json.dumps(run), encoding="utf-8")
    detail, contract = _get(TestClient(create_app()))
    assert detail["accuracy_state"] == INVALID_ARTIFACT
    assert detail["run_id"] is None and contract["accuracy"] is None
