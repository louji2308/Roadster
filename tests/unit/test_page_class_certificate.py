"""The coverage certificate names pages by class and says why a page was not read (TODO U-1-04)."""

from __future__ import annotations

from typing import Any

from contracts.models import CoveragePageClass, CoverageResponse, Mode, UnassessedPage
from roadster.coverage import build_coverage

DOC = "doc-a-abcdef"


def _extraction(*units: dict[str, Any]) -> dict[str, Any]:
    return {"records": list(units), "unmapped": []}


def _unit(page: int, status: str, reason: str | None = None) -> dict[str, Any]:
    return {
        "doc_id": DOC,
        "unit": "page",
        "ref": page,
        "status": status,
        "claims": 1 if status == "read" else 0,
        "reason": reason,
    }


def _page_map(*entries: tuple[int, str]) -> dict[str, Any]:
    return {
        "version": "1",
        "summary": {"pages": len(entries)},
        "documents": [],
        "pages": [
            {"file_sha": "a" * 64, "page_index": page, "class": page_class}
            for page, page_class in entries
        ],
    }


def test_each_page_class_counts_processed_unreadable_and_not_requested() -> None:
    coverage = build_coverage(
        _extraction(_unit(1, "read"), _unit(2, "abstained", "no text layer")),
        page_map=_page_map((1, "DIGITAL_TEXT"), (2, "SCANNED")),
        document_shas={DOC: "a" * 64},
    )

    assert coverage["pages"] == [
        CoveragePageClass(
            page_class="DIGITAL_TEXT", processed=1, unreadable=0, not_requested=0
        ).model_dump(mode="json"),
        CoveragePageClass(
            page_class="SCANNED", processed=0, unreadable=1, not_requested=0
        ).model_dump(mode="json"),
    ]


def test_an_unread_page_carries_the_reason_the_run_recorded() -> None:
    coverage = build_coverage(
        _extraction(_unit(4, "abstained", "no text layer")),
        page_map=_page_map((4, "SCANNED")),
        document_shas={DOC: "a" * 64},
    )

    assert coverage["unassessed_pages"] == [
        UnassessedPage(
            doc_id=DOC, page=4, page_class="SCANNED", reason="no text layer"
        ).model_dump(mode="json")
    ]


def test_a_page_in_the_map_with_no_unit_is_not_requested() -> None:
    coverage = build_coverage(
        _extraction(_unit(1, "read")),
        page_map=_page_map((1, "DIGITAL_TEXT"), (9, "VECTOR_DRAWING")),
        document_shas={DOC: "a" * 64},
    )

    page = coverage["unassessed_pages"][0]
    assert (page["page"], page["page_class"]) == (9, "VECTOR_DRAWING")
    assert "did not request" in page["reason"]
    assert coverage["pages"][1]["not_requested"] == 1


def test_no_page_map_leaves_the_page_certificate_empty() -> None:
    coverage = build_coverage(_extraction(_unit(1, "read")))

    assert coverage["pages"] == []
    assert coverage["unassessed_pages"] == []


def test_a_run_with_no_extraction_reports_no_pages() -> None:
    coverage = build_coverage(None)

    assert coverage["pages"] == []
    assert coverage["unassessed_pages"] == []


def test_the_api_response_carries_the_page_certificate() -> None:
    response = CoverageResponse(
        mode=Mode.REAL,
        records=[],
        pages=[CoveragePageClass(page_class="SCANNED", processed=0, unreadable=3, not_requested=0)],
        unassessed_pages=[
            UnassessedPage(doc_id=DOC, page=2, page_class="SCANNED", reason="no text layer")
        ],
    )

    dumped = response.model_dump(mode="json")
    assert dumped["pages"][0]["unreadable"] == 3
    assert dumped["unassessed_pages"][0]["page"] == 2
