"""The Matrix only lines up identifiable structures accepted by the run's matcher."""

from pathlib import Path
from typing import Any

from contracts.models import Basis, Claim, EmptyState, PdfLocation
from fastapi.testclient import TestClient
from roadster.api.app import create_app
from roadster.api.store import Store

from tests.api.seeding import add_project, seed_run
from tests.known_answers.builders import claim

PROJECT = "MATRIX-CHECK"


def _structure(doc: str, key: str, chainage: str, kind: str) -> list[Claim]:
    return [
        claim(
            f"{doc}-{key}-type", "structure_type", text=kind,
            entity=key, entity_type="table_row", doc=doc, basis=Basis.DESIGN,
        ),
        claim(
            f"{doc}-{key}-chainage", "chainage", chainage=chainage, number=chainage,
            entity=key, entity_type="table_row", doc=doc, basis=Basis.DESIGN,
        ),
    ]


def _rows(tmp_path: Path, claims: list[Claim]) -> list[dict[str, Any]]:
    store = Store(tmp_path)
    add_project(store, PROJECT)
    seed_run(store, PROJECT, claims=claims)
    response = TestClient(create_app(store=store)).get(f"/api/projects/{PROJECT}/structure-matrix")
    assert response.status_code == 200
    return response.json()["rows"]


def test_unreadable_local_row_is_excluded_and_valid_zero_is_preserved(tmp_path: Path) -> None:
    local = claim(
        "unreadable", "chainage", literal="0", empty_state=EmptyState.UNREADABLE,
        entity="local:traffic#p1#t0#r1", entity_type="table_row", doc="traffic",
    )
    ambiguous_column = local.model_copy(update={"id": "second-unreadable"})
    plain_chainage = claim(
        "unidentified", "chainage", number="200", chainage="200",
        entity="Km 0+200", entity_type="table_row", doc="traffic", basis=Basis.DESIGN,
    )
    [row] = _rows(tmp_path, [local, ambiguous_column, plain_chainage, *_structure("schedule", "BR-01", "0", "bridge")])
    assert row["label"] == "BR-01"
    assert row["chainage"] == "Km 0+000"
    assert row["status"] == "SINGLE_SOURCE"
    assert [cell["doc_id"] for cell in row["cells"]] == ["schedule"]


def test_different_source_keys_share_one_row_for_an_accepted_match(tmp_path: Path) -> None:
    claims = [
        *_structure("schedule", "BR-02", "12100", "bridge"),
        *_structure("report", "Km 12+100", "12100", "bridge"),
    ]
    [row] = _rows(tmp_path, claims)
    assert row["label"] == "BR-02"
    assert row["chainage"] == "Km 12+100"
    assert row["status"] == "LINKED"
    assert {cell["doc_id"] for cell in row["cells"]} == {"schedule", "report"}
    assert {item["id"] for cell in row["cells"] for item in cell["claims"]} == {item.id for item in claims}


def test_identical_code_with_conflicting_chainages_stays_on_separate_rows(tmp_path: Path) -> None:
    claims = [
        *_structure("schedule", "BR-02", "12100", "bridge"),
        *_structure("report", "BR-02", "12600", "bridge"),
    ]
    before, after = _rows(tmp_path, claims)
    assert [row["chainage"] for row in (before, after)] == ["Km 12+100", "Km 12+600"]
    assert before["id"] != after["id"]
    for row in (before, after):
        assert row["status"] == "UNRESOLVED"
        assert "different chainages" in row["reason"]
        assert len(row["cells"]) == 1


def test_known_code_keeps_its_source_without_inventing_a_chainage(tmp_path: Path) -> None:
    kind, _ = _structure("report", "BR-03", "500", "bridge")
    unreadable = claim(
        "location", "chainage", literal="0", empty_state=EmptyState.UNREADABLE,
        entity="BR-03", entity_type="table_row", doc="report",
        location=PdfLocation(page=1, bbox=(10, 15, 20, 25)),
    )
    [row] = _rows(tmp_path, [kind, unreadable])
    assert row["label"] == "BR-03"
    assert row["chainage"] is None
    assert row["cells"][0]["claims"][1]["empty_state"] == "UNREADABLE"
