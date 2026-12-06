from fastapi import FastAPI
from fastapi.testclient import TestClient
from roadster.api.routes import assurance
from roadster.api.routes.assurance import router


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_scoreboard_route_reports_not_run_without_artifact(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(assurance, "DEFAULT_OUT", tmp_path / "missing")
    response = _client().get("/api/assurance/scoreboard")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not run"
    assert body["accuracy"] is None
    assert response.headers["X-Roadster-Mode"] == "SYNTHETIC"


def test_scoreboard_route_serves_written_artifact(tmp_path, monkeypatch) -> None:
    (tmp_path / "scoreboard.json").write_text(
        '{"mode": "SYNTHETIC", "status": "scored", "run_id": "run-x"}', encoding="utf-8"
    )
    monkeypatch.setattr(assurance, "DEFAULT_OUT", tmp_path)
    body = _client().get("/api/assurance/scoreboard").json()
    assert body == {"mode": "SYNTHETIC", "status": "scored", "run_id": "run-x"}
