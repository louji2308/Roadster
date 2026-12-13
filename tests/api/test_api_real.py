"""The API serves only real workspaces: no demo project, no seeded data, honest refusals."""

from __future__ import annotations

import pytest
from contracts.models import SheetLocation
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.pipeline.cache import read_json
from roadster.registry.loader import load_provisions, load_rule_cards
from roadster.workspace.view import SUMMARY_FILE, VIEW_FILE, write_view

from tests.api.seeding import add_project, claim, finding, seed_run


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(store=Store(tmp_path / "data")))


def test_meta_reports_real_mode(client: TestClient) -> None:
    response = client.get("/api/meta")
    assert response.status_code == 200
    assert response.json()["mode"] == "REAL"


def test_no_project_exists_on_a_fresh_install(client: TestClient) -> None:
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_unknown_project_is_404(client: TestClient) -> None:
    assert client.get("/api/projects/NOPE/findings").status_code == 404
    assert client.get("/api/projects/NOPE/coverage").status_code == 404


def test_findings_of_a_workspace_without_a_run_are_refused(client: TestClient, tmp_path) -> None:
    store = Store(tmp_path / "data")
    client = TestClient(create_app(store=store))
    created = client.post("/api/projects", json=_project("P-REAL-01"))
    assert created.status_code == 201
    response = client.get("/api/projects/P-REAL-01/findings")
    assert response.status_code == 409
    assert response.json()["code"] == "NOT_RUN"


def test_rules_come_from_the_registry(client: TestClient) -> None:
    response = client.get("/api/rules")
    assert response.status_code == 200
    items = response.json()["items"]
    assert {item["id"] for item in items} == {card.id for card in load_rule_cards()}


@pytest.mark.parametrize("legacy", [False, True])
def test_workbench_spine_keeps_only_cited_claims(tmp_path, legacy: bool) -> None:
    store = Store(tmp_path)
    add_project(store, "CHECK")
    run = seed_run(
        store,
        "CHECK",
        claims=[claim(key, SheetLocation(sheet="Sheet", cell="A1")) for key in ("a", "b", "c")],
        findings=[finding("finding", ("a", "b"))],
    )
    payload = read_json(run / VIEW_FILE)
    payload["coverage"]["units"] = [
        {"doc_id": "doc", "unit": kind, "ref": ref, "status": "read", "claims": 0}
        for kind, ref in (("slide", 1), ("placemarks", "doc.kml"))
    ]
    write_view(run, payload)
    if legacy:
        (run / SUMMARY_FILE).unlink()
    client = TestClient(create_app(store=store))
    path = "/api/projects/CHECK/chainage-spine"
    assert [item["id"] for item in client.get(path + "?finding_claims_only=true").json()["claims"]] == ["a", "b"]
    assert [item["id"] for item in client.get(path).json()["claims"]] == ["a", "b", "c"]
    units = client.get("/api/projects/CHECK/coverage").json()["units"]
    assert [item["unit"] for item in units] == ["slide", "placemarks"]
    assert store.claim("c") is not None


def test_rule_cards_carry_their_provenance(client: TestClient) -> None:
    items = client.get("/api/rules").json()["items"]
    assert items
    assert all(item["provenance"] in {"A", "B", "C"} for item in items)
    assert all(item["provision_ids"] for item in items)


def test_rule_cards_carry_the_source_of_their_first_bound_provision(client: TestClient) -> None:
    provisions = {provision.id: provision for provision in load_provisions()}
    items = client.get("/api/rules").json()["items"]
    for item in items:
        provision = provisions.get(item["provision_ids"][0])
        if provision is None:
            assert item["citation"] is None
            continue
        assert item["citation"] == provision.citation
        assert item["source_url"] == str(provision.source_url)
        assert item["retrieved_on"] is None


def test_run_without_a_package_is_refused(client: TestClient, tmp_path) -> None:
    client = TestClient(create_app(store=Store(tmp_path / "data")))
    client.post("/api/projects", json=_project("P-REAL-02"))
    job = client.post("/api/projects/P-REAL-02/run")
    assert job.status_code == 202
    body = client.get(f"/api/jobs/{job.json()['job_id']}").json()
    assert body["error"]["code"] == "NO_PACKAGE"


def _project(project_id: str) -> dict:
    return {
        "id": project_id,
        "code": project_id,
        "mode": "REAL",
        "bid_date": None,
        "chainage_limits_m": None,
    }
