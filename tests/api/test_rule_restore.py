"""A restore clears a circuit-breaker demotion; the status afterwards is the registry's, and it persists."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from contracts.models import NotUsefulReason, Review, ReviewStatus
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store

CARD = "RC-SHOULDER-WIDTH"
OLD = datetime(2000, 1, 1, tzinfo=UTC)
RULE_OF = {f"G-{index}": CARD for index in range(1, 9)}


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Store:
    monkeypatch.setattr(Store, "_finding_rules", lambda self: RULE_OF)
    monkeypatch.setattr(Store, "finding", lambda self, finding_id: object())
    return Store(data_dir=tmp_path)


def _demote(store: Store) -> None:
    for index in range(1, 6):
        store.add_review(
            Review(
                finding_id=f"G-{index}",
                officer="TEST-OFFICER",
                status=ReviewStatus.NOT_USEFUL,
                reason_code=NotUsefulReason.WRONG_VALUE_READ,
                ts=OLD + timedelta(minutes=index),
            )
        )


def _status(client: TestClient) -> tuple[str, str | None]:
    card = next(item for item in client.get("/api/rules").json()["items"] if item["id"] == CARD)
    return card["status"], card["demotion_reason"]


def test_restoring_a_demoted_card_reads_as_the_registry_says_and_persists(
    store: Store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The registry says this card is ACTIVE; the breaker demoted it; a restore must read ACTIVE again.
    store._registry_status[CARD] = "ACTIVE"
    store._apply_state()
    _demote(store)
    client = TestClient(create_app(store=store))
    assert _status(client)[0] == "ADVISORY_ONLY"
    assert _status(client)[1] is not None

    response = client.post(f"/api/rules/{CARD}/restore")
    assert response.status_code == 200
    assert response.json()["restored"] is True
    assert _status(client) == ("ACTIVE", None)

    # A fresh process over the same data directory still reads ACTIVE.
    original = Store._apply_state

    def apply_with_active_card(self: Store) -> None:
        self._registry_status[CARD] = "ACTIVE"
        original(self)

    monkeypatch.setattr(Store, "_apply_state", apply_with_active_card)
    reloaded = Store(data_dir=tmp_path)
    assert _status(TestClient(create_app(store=reloaded))) == ("ACTIVE", None)


def test_a_rule_that_is_not_demoted_is_refused_and_keeps_the_registry_status(store: Store) -> None:
    client = TestClient(create_app(store=store))
    before = _status(client)
    response = client.post(f"/api/rules/{CARD}/restore")
    assert response.status_code == 409
    assert response.json()["code"] == "RULE_NOT_DEMOTED"
    assert _status(client) == before


def test_restoring_an_unknown_rule_is_not_found(store: Store) -> None:
    response = TestClient(create_app(store=store)).post("/api/rules/NO-SUCH-RULE/restore")
    assert response.status_code == 404
