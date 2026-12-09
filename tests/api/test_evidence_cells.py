"""Workbook evidence: the anchored cell and its row neighbours, served from the stored package."""

from __future__ import annotations

import pytest
from contracts.models import PdfLocation, SheetLocation
from fastapi.testclient import TestClient
from openpyxl import Workbook
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.workspace.packages import PACKAGE_DIR

from tests.api.seeding import add_project, claim, seed_run

PROJECT = "P-CELLS-01"
WORKBOOK = "schedule.xlsx"


@pytest.fixture
def stored(tmp_path):
    store = Store(tmp_path / "data")
    add_project(store, PROJECT)
    package = store.workspace_dir(PROJECT) / PACKAGE_DIR
    package.mkdir(parents=True)
    book = Workbook()
    sheet = book.active
    sheet.title = "Schedule"
    sheet["A2"] = "CH-1"
    sheet["B2"] = "label"
    sheet["C2"] = 4.5
    sheet["D2"] = "=C2*2"
    book.save(package / WORKBOOK)
    claims = [
        claim("CLM-C2", SheetLocation(sheet="Schedule", cell="C2")),
        claim("CLM-A2", SheetLocation(sheet="Schedule", cell="A2")),
        claim("CLM-E2", SheetLocation(sheet="Schedule", cell="E2")),
        claim("CLM-PDF", PdfLocation(page=1, bbox=(0.0, 0.0, 10.0, 10.0))),
        claim("CLM-NOSHEET", SheetLocation(sheet="Missing", cell="C2")),
        claim("CLM-NODOC", SheetLocation(sheet="Schedule", cell="C2"), doc_id="SYN-DOC-GONE"),
        claim("CLM-PDFDOC", SheetLocation(sheet="Schedule", cell="C2"), doc_id="SYN-DOC-PDF"),
    ]
    seed_run(
        store,
        PROJECT,
        claims=claims,
        documents={"SYN-DOC-WB": WORKBOOK, "SYN-DOC-PDF": "report.pdf"},
    )
    return TestClient(create_app(store=store))


def _cells(client: TestClient, claim_id: str) -> list[dict]:
    response = client.get(f"/api/evidence/{claim_id}/cells")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "REAL"
    return body["cells"]


def test_anchor_cell_and_row_neighbours_are_returned(stored: TestClient) -> None:
    assert _cells(stored, "CLM-C2") == [
        {"cell": "B2", "literal": "label", "formula": None},
        {"cell": "C2", "literal": "4.5", "formula": None},
        {"cell": "D2", "literal": "", "formula": "=C2*2"},
    ]


def test_anchor_in_the_first_column_has_no_left_neighbour(stored: TestClient) -> None:
    assert _cells(stored, "CLM-A2") == [
        {"cell": "A2", "literal": "CH-1", "formula": None},
        {"cell": "B2", "literal": "label", "formula": None},
    ]


def test_empty_anchor_cell_is_returned_as_an_empty_literal(stored: TestClient) -> None:
    assert _cells(stored, "CLM-E2") == [
        {"cell": "D2", "literal": "", "formula": "=C2*2"},
        {"cell": "E2", "literal": "", "formula": None},
    ]


def test_pdf_anchor_is_refused_not_answered_with_an_empty_list(stored: TestClient) -> None:
    response = stored.get("/api/evidence/CLM-PDF/cells")
    assert response.status_code == 422
    assert response.json()["code"] == "EVIDENCE_CELLS_UNAVAILABLE"


def test_missing_sheet_is_refused(stored: TestClient) -> None:
    response = stored.get("/api/evidence/CLM-NOSHEET/cells")
    assert response.status_code == 422
    assert response.json()["code"] == "EVIDENCE_CELLS_UNAVAILABLE"


def test_document_outside_the_run_is_refused(stored: TestClient) -> None:
    response = stored.get("/api/evidence/CLM-NODOC/cells")
    assert response.status_code == 422
    assert "not part of this workspace run" in response.json()["message"]


def test_non_workbook_document_is_refused(stored: TestClient) -> None:
    response = stored.get("/api/evidence/CLM-PDFDOC/cells")
    assert response.status_code == 422
    assert response.json()["message"] == "the source document is not a workbook"


def test_unknown_claim_is_404(stored: TestClient) -> None:
    assert stored.get("/api/evidence/CLM-NOPE/cells").status_code == 404
