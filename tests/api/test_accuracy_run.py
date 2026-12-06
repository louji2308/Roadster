import json

from fastapi.testclient import TestClient
from roadster import REPO_ROOT
from roadster.api.app import create_app
from roadster.api.routes import assurance
from roadster.assure.runner import run_assurance

MANIFEST = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"


def _record_run(tmp_path, monkeypatch):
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
    findings_path = tmp_path / "findings.json"
    findings_path.write_text(json.dumps(findings), encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_bytes(MANIFEST.read_bytes())
    out = tmp_path / "out"
    run_assurance(
        findings=findings_path,
        manifest=manifest_path,
        extraction=tmp_path / "absent-extraction.json",
        out=out,
    )
    monkeypatch.setattr(assurance, "DEFAULT_OUT", out)
    monkeypatch.setattr(assurance, "DEFAULT_FINDINGS", findings_path)
    monkeypatch.setattr(assurance, "DEFAULT_MANIFEST", manifest_path)
    return json.loads((out / assurance.SCOREBOARD_FILE).read_text(encoding="utf-8"))


def test_missing_run_is_not_scored(tmp_path, monkeypatch):
    monkeypatch.setattr(assurance, 'DEFAULT_OUT', tmp_path)
    client = TestClient(create_app())
    body = client.get('/api/assurance/scoreboard').json()
    assert body['accuracy'] is None
    assert body['run_id'] is None
    assert body['mode'] == 'SYNTHETIC'
    assert client.get('/api/assurance/detail').json()['status'] == 'not run'


def test_recorded_run_and_inconsistent_id(tmp_path, monkeypatch):
    recorded = _record_run(tmp_path, monkeypatch)
    client = TestClient(create_app())
    contract = client.get('/api/assurance/scoreboard').json()
    detail = client.get('/api/assurance/detail', params={'run_id': contract['run_id']}).json()
    assert contract['accuracy'] == recorded['accuracy']
    assert contract['run_id'] == detail['run_id'] == recorded['run_id']
    assert detail['mode'] == 'SYNTHETIC'
    error = client.get('/api/assurance/detail', params={'run_id': 'different'})
    assert error.status_code == 409
    assert 'inconsisten' in error.text.lower()
