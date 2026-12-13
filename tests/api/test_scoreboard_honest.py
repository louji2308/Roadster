"""The scoreboard reports officer-verified precision honestly: none yet with no reviews, a Wilson interval otherwise."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from contracts.models import NotUsefulReason, Review, ReviewStatus, SheetLocation
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.metrics.wilson import wilson_interval

from tests.api.seeding import add_project, claim, finding, seed_run

PROJECT = "P-SCORE-01"
FINDING_IDS = ("SYN-F-1", "SYN-F-2", "SYN-F-3")
TS = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def private_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "private"
    root.mkdir()
    monkeypatch.setenv("ROADSTER_PRIVATE", str(root))
    return root


def _store(root: Path, runtime_seconds: float | None = None) -> Store:
    store = Store(root)
    add_project(store, PROJECT)
    claims = [
        claim("CLM-1", SheetLocation(sheet="SYN", cell="A1")),
        claim("CLM-2", SheetLocation(sheet="SYN", cell="A2")),
    ]
    seed_run(
        store,
        PROJECT,
        claims=claims,
        findings=[finding(item, ("CLM-1", "CLM-2")) for item in FINDING_IDS],
        runtime_seconds=runtime_seconds,
    )
    return Store(root)


def _review(store: Store, finding_id: str, status: ReviewStatus) -> None:
    reason = NotUsefulReason.WRONG_VALUE_READ if status is ReviewStatus.NOT_USEFUL else None
    store.add_review(
        Review(
            finding_id=finding_id, officer="SYN-OFFICER", status=status, reason_code=reason, ts=TS
        )
    )


def _scoreboard(store: Store) -> dict:
    response = TestClient(create_app(store=store)).get(
        "/api/assurance/scoreboard", params={"project_id": PROJECT}
    )
    assert response.status_code == 200
    return response.json()


def test_no_reviews_gives_null_precision_and_none_yet(tmp_path: Path) -> None:
    accuracy = _scoreboard(_store(tmp_path / "data"))["accuracy"]
    assert accuracy["precision"] is None
    assert accuracy["precision_label"] == "none yet"
    assert accuracy["interval"] is None
    assert accuracy["reviewed"] == 0
    assert accuracy["confirmed"] == 0
    assert accuracy["not_useful"] == 0
    assert "not measured" in accuracy["recall_statement"]


def test_two_confirmed_and_one_not_useful_gives_two_thirds_with_interval(tmp_path: Path) -> None:
    store = _store(tmp_path / "data")
    _review(store, "SYN-F-1", ReviewStatus.CONFIRMED)
    _review(store, "SYN-F-2", ReviewStatus.CONFIRMED)
    _review(store, "SYN-F-3", ReviewStatus.NOT_USEFUL)

    accuracy = _scoreboard(store)["accuracy"]
    assert accuracy["reviewed"] == 3
    assert accuracy["confirmed"] == 2
    assert accuracy["not_useful"] == 1
    assert accuracy["precision"] == pytest.approx(2 / 3)
    assert accuracy["precision_label"] == "67%"
    expected = wilson_interval(2, 3)
    assert expected is not None
    assert accuracy["interval"] == pytest.approx(list(expected))
    assert accuracy["method"]
    assert "not measured" in accuracy["recall_statement"]


def test_recall_statement_is_not_measured_without_a_labelled_set(tmp_path: Path) -> None:
    accuracy = _scoreboard(_store(tmp_path / "data"))["accuracy"]
    assert accuracy["recall_statement"].startswith("Recall: not measured")


def test_runtime_seconds_of_the_run_is_served_on_the_scoreboard(tmp_path: Path) -> None:
    body = _scoreboard(_store(tmp_path / "data", runtime_seconds=12.3))
    assert body["runtime_seconds"] == 12.3


def test_a_run_without_a_recorded_time_serves_null_runtime(tmp_path: Path) -> None:
    body = _scoreboard(_store(tmp_path / "data"))
    assert "runtime_seconds" in body
    assert body["runtime_seconds"] is None


def test_reviewed_counts_every_saved_status_but_precision_counts_two(tmp_path: Path) -> None:
    store = _store(tmp_path / "data")
    _review(store, "SYN-F-1", ReviewStatus.CONFIRMED)
    _review(store, "SYN-F-2", ReviewStatus.FOLLOW_UP)

    accuracy = _scoreboard(store)["accuracy"]
    assert accuracy["reviewed"] == 2
    assert accuracy["confirmed"] == 1
    assert accuracy["not_useful"] == 0
    assert accuracy["precision_label"] == "100%"
