import json

from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.routes import assurance


def test_missing_run_is_not_scored(tmp_path, monkeypatch):
    monkeypatch.setattr(assurance, 'DEFAULT_OUT', tmp_path)
    client = TestClient(create_app())
    body = client.get('/api/assurance/scoreboard').json()
    assert body['accuracy'] is None
    assert body['run_id'] is None
    assert body['mode'] == 'SYNTHETIC'
    assert client.get('/api/assurance/detail').json()['status'] == 'not run'


def test_recorded_run_and_inconsistent_id(tmp_path, monkeypatch):
    source = assurance.DEFAULT_OUT / assurance.SCOREBOARD_FILE
    recorded = json.loads(source.read_text(encoding='utf-8'))
    (tmp_path / 'scoreboard.json').write_text(json.dumps(recorded), encoding='utf-8')
    monkeypatch.setattr(assurance, 'DEFAULT_OUT', tmp_path)
    client = TestClient(create_app())
    contract = client.get('/api/assurance/scoreboard').json()
    detail = client.get('/api/assurance/detail', params={'run_id': contract['run_id']}).json()
    assert contract['accuracy'] == recorded['accuracy']
    assert contract['run_id'] == detail['run_id'] == recorded['run_id']
    assert detail['mode'] == 'SYNTHETIC'
    error = client.get('/api/assurance/detail', params={'run_id': 'different'})
    assert error.status_code == 409
    assert 'inconsisten' in error.text.lower()
