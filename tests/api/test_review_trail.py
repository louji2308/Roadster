"""The review trail (contract 2.6.0): who saved each review, and when, read back and read-only."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from contracts.models import Mode, Review, ReviewStatus, SheetLocation
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from roadster import REPO_ROOT
from roadster.api.app import create_app
from roadster.api.store import REVIEW_FILE, Store

from tests.api.seeding import add_project, claim, finding, seed_run

PROJECT = "P-TRAIL-01"
OTHER_PROJECT = "P-TRAIL-02"
FIRST, SECOND, THIRD = "SYN-F-1", "SYN-F-2", "SYN-F-3"
OTHER_FINDING = "SYN-F-9"


def _claims() -> list:
    return [
        claim("CLM-1", SheetLocation(sheet="SYN", cell="A1")),
        claim("CLM-2", SheetLocation(sheet="SYN", cell="A2")),
    ]


def _store(root: Path) -> Store:
    store = Store(root)
    add_project(store, PROJECT)
    add_project(store, OTHER_PROJECT)
    seed_run(
        store,
        PROJECT,
        claims=_claims(),
        findings=[finding(item, ("CLM-1", "CLM-2")) for item in (FIRST, SECOND, THIRD)],
    )
    seed_run(
        store,
        OTHER_PROJECT,
        claims=_claims(),
        findings=[finding(OTHER_FINDING, ("CLM-1", "CLM-2"))],
    )
    return Store(root)


def _review(
    finding_id: str,
    status: str = "CONFIRMED",
    *,
    officer: str = "SYN-OFFICER",
    reason: str | None = None,
    ts: str = "2026-12-09T10:00:00+05:30",
) -> dict:
    return {
        "finding_id": finding_id,
        "officer": officer,
        "status": status,
        "reason_code": reason,
        "remarks": "SYN remark",
        "ts": ts,
    }


def _save(client: TestClient, **kwargs: object) -> None:
    body = _review(**kwargs)  # type: ignore[arg-type]
    response = client.post(f"/api/findings/{body['finding_id']}/review", json=body)
    assert response.status_code == 200


def _trail(client: TestClient, project: str = PROJECT) -> dict:
    response = client.get(f"/api/projects/{project}/reviews")
    assert response.status_code == 200
    return response.json()


def test_a_saved_review_shows_its_officer_and_time(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=FIRST)

    body = _trail(client)
    assert body["mode"] == "REAL"
    (item,) = body["items"]
    assert item == {
        "finding_id": FIRST,
        "status": "CONFIRMED",
        "reason_code": None,
        "officer": "SYN-OFFICER",
        "saved_at": "2026-12-09T04:30:00Z",
    }


def test_the_trail_survives_a_reload_and_keeps_the_reason_code(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=SECOND, status="NOT_USEFUL", reason="WRONG_VALUE_READ")

    stored = json.loads((tmp_path / REVIEW_FILE).read_text(encoding="utf-8"))
    assert stored[SECOND]["officer"] == "SYN-OFFICER"
    assert stored[SECOND]["ts"]

    reloaded = TestClient(create_app(store=Store(tmp_path)))
    (item,) = _trail(reloaded)["items"]
    assert (item["finding_id"], item["status"], item["reason_code"]) == (
        SECOND,
        "NOT_USEFUL",
        "WRONG_VALUE_READ",
    )
    assert item["officer"] == "SYN-OFFICER"
    assert item["saved_at"] == "2026-12-09T04:30:00Z"


def test_only_reviewed_findings_are_listed_in_the_runs_order(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=THIRD, officer="SYN-THIRD", ts="2026-12-09T09:00:00+00:00")
    _save(client, finding_id=FIRST, officer="SYN-FIRST", ts="2026-12-09T11:00:00+00:00")

    items = _trail(client)["items"]
    assert [(item["finding_id"], item["officer"]) for item in items] == [
        (FIRST, "SYN-FIRST"),
        (THIRD, "SYN-THIRD"),
    ]


def test_a_later_save_replaces_the_earlier_review_of_the_same_finding(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=FIRST, officer="SYN-A", ts="2026-12-09T09:00:00+00:00")
    _save(client, finding_id=FIRST, status="RESOLVED", officer="SYN-B", ts="2026-12-09T12:30:00+00:00")

    (item,) = _trail(client)["items"]
    assert (item["status"], item["officer"], item["saved_at"]) == (
        "RESOLVED",
        "SYN-B",
        "2026-12-09T12:30:00Z",
    )


def test_a_run_with_no_review_has_an_empty_trail(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    assert _trail(client) == {"mode": "REAL", "items": []}


def test_a_review_in_another_project_is_not_in_this_trail(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=OTHER_FINDING)

    assert _trail(client)["items"] == []
    assert [item["finding_id"] for item in _trail(client, OTHER_PROJECT)["items"]] == [OTHER_FINDING]


def test_an_unrecorded_officer_or_time_is_null_not_guessed(tmp_path: Path) -> None:
    store = _store(tmp_path)
    # A blank officer name is kept as saved; the trail reports it as not recorded.
    store.reviews[FIRST] = Review(
        finding_id=FIRST,
        officer="   ",
        status=ReviewStatus.FOLLOW_UP,
        ts="2026-12-09T10:00:00+00:00",  # type: ignore[arg-type]
    )
    # A record with no time (built without validation, as an older store could hold) has no time.
    store.reviews[SECOND] = Review.model_construct(
        finding_id=SECOND, officer="SYN-OFFICER", status=ReviewStatus.CONFIRMED, ts=None
    )
    client = TestClient(create_app(store=store))

    first, second = _trail(client)["items"]
    assert first["finding_id"] == FIRST
    assert first["officer"] is None
    assert first["saved_at"] == "2026-12-09T10:00:00Z"
    assert second["finding_id"] == SECOND
    assert second["officer"] == "SYN-OFFICER"
    assert second["saved_at"] is None


def test_an_unknown_project_returns_the_existing_404_shape(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    trail = client.get("/api/projects/NOPE/reviews")
    existing = client.get("/api/projects/NOPE/findings")

    assert trail.status_code == 404
    assert trail.json() == existing.json()
    assert trail.json()["code"] == "NOT_FOUND"
    assert trail.headers["x-roadster-mode"] == Mode.REAL.value


def test_a_workspace_with_no_run_is_refused_like_the_other_reads(tmp_path: Path) -> None:
    store = Store(tmp_path)
    add_project(store, PROJECT)
    client = TestClient(create_app(store=store))

    trail = client.get(f"/api/projects/{PROJECT}/reviews")
    assert trail.status_code == 409
    assert trail.json() == client.get(f"/api/projects/{PROJECT}/overview").json()
    assert trail.json()["code"] == "NOT_RUN"


def test_reading_the_trail_changes_nothing(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=FIRST)
    before = (tmp_path / REVIEW_FILE).read_bytes()

    _trail(client)
    _trail(client)

    assert (tmp_path / REVIEW_FILE).read_bytes() == before
    assert client.post(f"/api/projects/{PROJECT}/reviews").status_code == 405


def test_the_response_matches_the_openapi_schema(tmp_path: Path) -> None:
    spec = yaml.safe_load((REPO_ROOT / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))
    schema = {"$ref": "#/components/schemas/ReviewTrailResponse", "components": spec["components"]}
    client = TestClient(create_app(store=_store(tmp_path)))
    _save(client, finding_id=FIRST)
    _save(client, finding_id=SECOND, status="NOT_USEFUL", reason="OTHER")

    Draft202012Validator(schema).validate(_trail(client))
    operation = spec["paths"]["/api/projects/{project_id}/reviews"]["get"]
    assert operation["operationId"] == "getReviews"
