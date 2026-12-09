"""Officer review actions: the four statuses persist across a reload; the rest are refused."""

from __future__ import annotations

from pathlib import Path

import pytest
from contracts.models import SheetLocation
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store

from tests.api.seeding import add_project, claim, finding, seed_run

PROJECT = "P-REVIEW-01"
FINDING_ID = "SYN-F-1"


def _store_with_finding(root: Path) -> Store:
    store = Store(root)
    add_project(store, PROJECT)
    claims = [
        claim("CLM-1", SheetLocation(sheet="SYN", cell="A1")),
        claim("CLM-2", SheetLocation(sheet="SYN", cell="A2")),
    ]
    seed_run(store, PROJECT, claims=claims, findings=[finding(FINDING_ID, ("CLM-1", "CLM-2"))])
    return Store(root)


def _body(status: str, reason: str | None = None) -> dict:
    return {
        "finding_id": FINDING_ID,
        "officer": "SYN-OFFICER",
        "status": status,
        "reason_code": reason,
        "remarks": "SYN remark",
        "ts": "2026-12-09T10:00:00+00:00",
    }


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        ("CONFIRMED", None),
        ("NOT_USEFUL", "WRONG_VALUE_READ"),
        ("RESOLVED", None),
        ("FOLLOW_UP", None),
    ],
)
def test_each_review_status_persists_across_a_reload(
    tmp_path: Path, status: str, reason: str | None
) -> None:
    client = TestClient(create_app(store=_store_with_finding(tmp_path)))
    response = client.post(f"/api/findings/{FINDING_ID}/review", json=_body(status, reason))
    assert response.status_code == 200
    assert response.json()["review"]["status"] == status

    reloaded = Store(tmp_path)
    review = reloaded.review_for(FINDING_ID)
    assert review is not None
    assert review.status == status
    assert review.reason_code == reason
    assert review.remarks == "SYN remark"

    listed = TestClient(create_app(store=reloaded)).get(
        f"/api/projects/{PROJECT}/findings", params={"status": status}
    )
    assert [item["id"] for item in listed.json()["items"]] == [FINDING_ID]


def test_not_useful_without_a_reason_is_refused(tmp_path: Path) -> None:
    client = TestClient(create_app(store=_store_with_finding(tmp_path)))
    response = client.post(f"/api/findings/{FINDING_ID}/review", json=_body("NOT_USEFUL"))
    assert response.status_code == 422
    assert response.json()["code"] == "REASON_REQUIRED"
    assert Store(tmp_path).review_for(FINDING_ID) is None


@pytest.mark.parametrize("status", ["OPEN", "CONFIRM", "CLOSED"])
def test_statuses_outside_the_review_actions_are_refused(tmp_path: Path, status: str) -> None:
    client = TestClient(create_app(store=_store_with_finding(tmp_path)))
    response = client.post(f"/api/findings/{FINDING_ID}/review", json=_body(status))
    assert response.status_code == 422
    assert Store(tmp_path).review_for(FINDING_ID) is None
