"""Evidence crops: a claim's own page and box are drawn; a claim without a region is refused with a reason."""

from __future__ import annotations

import io

import pytest
from contracts.models import PdfLocation
from fastapi.testclient import TestClient
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from roadster.api.app import create_app
from roadster.api.store import Store
from roadster.workspace.packages import PACKAGE_DIR

from tests.api.seeding import add_project, claim, seed_run

PROJECT = "P-CROP-01"
DOCUMENT = "inline.pdf"
PNG = b"\x89PNG"


def _inline_pdf() -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.drawString(72, 700, "Span 12 m")
    pdf.showPage()
    pdf.drawString(72, 700, "Second page")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


@pytest.fixture
def client(tmp_path):
    store = Store(tmp_path / "data")
    add_project(store, PROJECT)
    package = store.workspace_dir(PROJECT) / PACKAGE_DIR
    package.mkdir(parents=True)
    (package / DOCUMENT).write_bytes(_inline_pdf())
    claims = [
        claim("CLM-BOX", PdfLocation(page=1, bbox=(72.0, 132.0, 140.0, 146.0))),
        claim("CLM-PAGE2", PdfLocation(page=2, bbox=(72.0, 132.0, 140.0, 146.0))),
        claim("CLM-NOBOX", PdfLocation(page=1, bbox=(0.0, 0.0, 0.0, 0.0))),
        claim("CLM-NOPAGE", PdfLocation(page=9, bbox=(72.0, 132.0, 140.0, 146.0))),
    ]
    seed_run(store, PROJECT, claims=claims, documents={"SYN-DOC-WB": DOCUMENT})
    return TestClient(create_app(store=store))


def test_a_claim_with_its_own_box_is_drawn_from_its_own_page(client: TestClient) -> None:
    first = client.get("/api/evidence/CLM-BOX/crop")
    second = client.get("/api/evidence/CLM-PAGE2/crop")
    assert first.status_code == 200 and second.status_code == 200
    assert first.content.startswith(PNG) and second.content.startswith(PNG)
    assert first.content != second.content


def test_a_small_token_is_cropped_with_enough_context_to_read(client: TestClient) -> None:
    image = Image.open(io.BytesIO(client.get("/api/evidence/CLM-BOX/crop").content))
    # 300 x 100 points at 150 dpi, not the 68 x 14 point token with its padding.
    assert image.width >= 600 and image.height >= 200


def test_a_claim_without_a_region_is_refused_with_a_reason(client: TestClient) -> None:
    response = client.get("/api/evidence/CLM-NOBOX/crop")
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "EVIDENCE_PAGE_UNAVAILABLE"
    assert "page 1" in body["message"]
    assert "no region" in body["message"]


def test_a_page_outside_the_document_is_refused_with_a_reason(client: TestClient) -> None:
    response = client.get("/api/evidence/CLM-NOPAGE/crop")
    assert response.status_code == 422
    assert "outside the document" in response.json()["message"]
