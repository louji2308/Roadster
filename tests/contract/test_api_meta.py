import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from roadster import CONTRACTS_VERSION, REPO_ROOT
from roadster.api.app import create_app


def _api_meta_schema() -> dict:
    spec = yaml.safe_load((REPO_ROOT / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))
    return spec["components"]["schemas"]["ApiMeta"]


def test_api_meta_matches_c3() -> None:
    client = TestClient(create_app())
    response = client.get("/api/meta")

    assert response.status_code == 200
    payload = response.json()
    Draft202012Validator(_api_meta_schema()).validate(payload)
    assert payload["contract_version"] == CONTRACTS_VERSION
    assert response.headers["x-roadster-mode"] == payload["mode"]


def test_mode_is_explicit_and_defaults_to_synthetic(monkeypatch) -> None:
    monkeypatch.delenv("ROADSTER_MODE", raising=False)
    client = TestClient(create_app())
    assert client.get("/api/meta").json()["mode"] == "SYNTHETIC"

    monkeypatch.setenv("ROADSTER_MODE", "REAL")
    assert client.get("/api/meta").json()["mode"] == "REAL"
