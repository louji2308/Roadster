"""The findings list, the saved reviews and both exports describe the same run (P13-06).

Findings are raised by the real engines on inline SYN-* claims, stored as a run, and then read back
only through the API routes: the list, the review write, and ``export?kind=workbook|letter``.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import pdfplumber
from contracts.models import Claim, Finding
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.export.model import MACHINE_LINE

from tests.api.seeding import add_project, seed_run
from tests.export.builders import calculated
from tests.export.builders import findings as direct_findings
from tests.skeptic.factories import claim

PROJECT = "P-RECON-01"
HEADER_ROW = 5
WORKBOOK_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _stored_run(root: Path) -> tuple[Store, list[Finding]]:
    """Two calculated findings (derived length, BOQ amount) and two direct comparisons, in one run."""
    items, calculated_claims = calculated()
    direct_claims: list[Claim] = [
        claim("a", "10.00", entity="SYN-CH-001", doc_id="SYN-DOC-A", extractor="ext-a"),
        claim("b", "12.00", entity="SYN-CH-001", doc_id="SYN-DOC-B", extractor="ext-b"),
        claim("c", "10.50", entity="SYN-CH-002", doc_id="SYN-DOC-A", extractor="ext-a"),
        claim("d", "11.00", entity="SYN-CH-002", doc_id="SYN-DOC-B", extractor="ext-b"),
    ]
    stored = [*items, *direct_findings()]
    store = Store(root)
    add_project(store, PROJECT)
    seed_run(store, PROJECT, claims=[*calculated_claims, *direct_claims], findings=stored)
    return Store(root), stored


def _review(client: TestClient, finding_id: str, status: str, reason: str | None = None) -> None:
    response = client.post(
        f"/api/findings/{finding_id}/review",
        json={
            "finding_id": finding_id,
            "officer": "SYN-OFFICER",
            "status": status,
            "reason_code": reason,
            "remarks": "SYN remark",
            "ts": "2026-12-09T10:00:00+00:00",
        },
    )
    assert response.status_code == 200


def _listed(client: TestClient, **params: str) -> list[str]:
    response = client.get(f"/api/projects/{PROJECT}/findings", params=params)
    assert response.status_code == 200
    return [item["id"] for item in response.json()["items"]]


def _export(client: TestClient, kind: str) -> bytes:
    response = client.get(f"/api/projects/{PROJECT}/export", params={"kind": kind})
    assert response.status_code == 200
    assert response.headers["X-Roadster-Mode"] == "REAL"
    return response.content


def _workbook_findings(data: bytes) -> list[dict[str, Any]]:
    """The Findings sheet as one dict per finding row, keyed by the header text."""
    sheet = load_workbook(io.BytesIO(data))["Findings"]
    rows = list(sheet.iter_rows(values_only=True))
    header = [str(cell) for cell in rows[HEADER_ROW - 1]]
    return [dict(zip(header, row, strict=True)) for row in rows[HEADER_ROW:]]


def _letter_pages(data: bytes) -> list[str]:
    with pdfplumber.open(io.BytesIO(data)) as document:
        return [" ".join((page.extract_text() or "").split()) for page in document.pages]


def _setup(tmp_path: Path) -> tuple[TestClient, list[Finding]]:
    store, stored = _stored_run(tmp_path)
    client = TestClient(create_app(store=store))
    length, line = stored[0], stored[1]
    _review(client, length.id, "CONFIRMED")
    _review(client, line.id, "NOT_USEFUL", "WRONG_VALUE_READ")
    return client, stored


def test_unfiltered_list_and_workbook_hold_the_same_finding_ids(tmp_path: Path) -> None:
    client, stored = _setup(tmp_path)
    listed = _listed(client)
    rows = _workbook_findings(_export(client, "workbook"))
    exported = [row["Finding"] for row in rows]
    assert len(listed) == len(set(listed)) == len(stored)
    assert len(exported) == len(set(exported))
    assert set(exported) == set(listed) == {item.id for item in stored}


def test_saved_reviews_carry_the_same_id_and_status_in_list_and_workbook(tmp_path: Path) -> None:
    client, stored = _setup(tmp_path)
    length, line = stored[0], stored[1]
    by_id = {row["Finding"]: row["Review status"] for row in _workbook_findings(_export(client, "workbook"))}
    assert by_id[length.id] == "CONFIRMED"
    assert by_id[line.id] == "NOT_USEFUL"
    # Every status the list can filter on names the same findings as the workbook does.
    for status in ("CONFIRMED", "NOT_USEFUL", "OPEN"):
        assert set(_listed(client, status=status)) == {i for i, s in by_id.items() if s == status}
    assert _listed(client, status="CONFIRMED") == [length.id]
    assert _listed(client, status="NOT_USEFUL") == [line.id]
    assert len(_listed(client, status="OPEN")) == len(stored) - 2


def test_workbook_and_letter_carry_the_machine_generated_marking(tmp_path: Path) -> None:
    client, stored = _setup(tmp_path)
    workbook = load_workbook(io.BytesIO(_export(client, "workbook")))
    for sheet in workbook.worksheets:
        assert sheet["A1"].value == MACHINE_LINE
    rows = _workbook_findings(_export(client, "workbook"))
    assert len(rows) == len(stored)
    assert all(row["Machine label"] == MACHINE_LINE for row in rows)
    pages = _letter_pages(_export(client, "letter"))
    assert pages
    assert all(MACHINE_LINE in page for page in pages)


def test_letter_reads_the_workbook_ids_and_comparison_for_derived_length_and_boq(
    tmp_path: Path,
) -> None:
    client, stored = _setup(tmp_path)
    length, line = stored[0], stored[1]
    rows = {row["Finding"]: row for row in _workbook_findings(_export(client, "workbook"))}
    letter = " ".join(_letter_pages(_export(client, "letter")))
    assert set(rows) == {item.id for item in stored}
    for finding_id in rows:
        assert finding_id in letter
    for finding in (length, line):
        row = rows[finding.id]
        assert str(row["Comparison"]).startswith("Calculation:")
        assert row["Comparison"] in letter
        assert row["Sources"] in letter
        assert row["Review status"] in letter
    assert "stated length 4.999 km; computed length 5.000 km" in rows[length.id]["Comparison"]
    assert "stated amount 12; calculated amount 10.00" in rows[line.id]["Comparison"]


def test_exports_keep_every_finding_when_the_list_is_filtered(tmp_path: Path) -> None:
    client, stored = _setup(tmp_path)
    assert len(_listed(client, status="CONFIRMED")) == 1
    exported = {row["Finding"] for row in _workbook_findings(_export(client, "workbook"))}
    assert exported == {item.id for item in stored}
    assert _export(client, "workbook")[:2] == b"PK"
    assert _export(client, "letter")[:5] == b"%PDF-"
    response = client.get(f"/api/projects/{PROJECT}/export", params={"kind": "workbook"})
    assert response.headers["content-type"] == WORKBOOK_TYPE


def test_dashboard_uses_the_same_findings_and_latest_review_statuses(tmp_path: Path) -> None:
    client, stored = _setup(tmp_path)
    [dashboard] = _letter_pages(_export(client, "dashboard"))
    assert MACHINE_LINE in dashboard
    assert "Showing 2 of 2 open or follow-up" in dashboard
    assert set(_listed(client, status="OPEN")) == {item.id for item in stored[2:]}
    assert all(item.id in dashboard for item in stored[2:])
    assert all(item.id not in dashboard for item in stored[:2])
    _review(client, stored[2].id, "RESOLVED")
    [updated] = _letter_pages(_export(client, "dashboard"))
    assert "Showing 1 of 1 open or follow-up" in updated
    assert stored[2].id not in updated and stored[3].id in updated
