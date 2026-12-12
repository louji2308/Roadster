"""Page-level reading: cached pages are never re-read, and one bad chunk loses only its own pages."""

from __future__ import annotations

from pathlib import Path

from reportlab.pdfgen import canvas
from roadster.extract.isolation import extract_pdf_isolated
from roadster.extract.pages import EXTRACTOR, PageReader
from roadster.pagemap.store import PAGE_ARTIFACT_VERSION, PageStore


def _three_page_pdf(path: Path) -> tuple[Path, str]:
    writer = canvas.Canvas(str(path))
    for number in (1, 2, 3):
        writer.drawString(72, 720, f"PAGE {number}")
        writer.showPage()
    writer.save()
    from roadster.ingest.inventory import inspect_document

    return path, inspect_document(path).sha256


def test_every_page_is_stored_on_the_first_read(tmp_path: Path) -> None:
    path, digest = _three_page_pdf(tmp_path / "doc.pdf")
    store = PageStore(tmp_path / "store")
    reader = PageReader(store)

    result = reader.read(path, digest)

    assert [page.number for page in result.pages] == [1, 2, 3]
    assert result.coverage.eligible == 3
    assert reader.pages_read_from_pdf == 3
    assert store.page_count(digest, EXTRACTOR) == 3
    assert all(store.has(digest, number, EXTRACTOR, PAGE_ARTIFACT_VERSION) for number in (1, 2, 3))


def test_a_second_read_opens_no_page_of_the_pdf(tmp_path: Path) -> None:
    path, digest = _three_page_pdf(tmp_path / "doc.pdf")
    store = PageStore(tmp_path / "store")
    PageReader(store).read(path, digest)

    reader = PageReader(store)
    result = reader.read(path, digest)

    assert [page.number for page in result.pages] == [1, 2, 3]
    assert reader.pages_read_from_pdf == 0
    assert reader.documents_from_store == 1


def test_only_the_missing_page_is_read_again(tmp_path: Path) -> None:
    path, digest = _three_page_pdf(tmp_path / "doc.pdf")
    store = PageStore(tmp_path / "store")
    PageReader(store).read(path, digest)
    store.path_for(digest, 2, EXTRACTOR, PAGE_ARTIFACT_VERSION).unlink()
    calls: list[list[int] | None] = []

    def recording_reader(source: Path, pages: list[int] | None):
        calls.append(pages)
        return extract_pdf_isolated(source, pages)

    reader = PageReader(store, reader=recording_reader)
    result = reader.read(path, digest)

    assert calls == [[2]]
    assert [page.number for page in result.pages] == [1, 2, 3]
    assert reader.pages_read_from_pdf == 1


def test_a_failed_chunk_marks_only_its_own_page_unreadable(tmp_path: Path) -> None:
    path, digest = _three_page_pdf(tmp_path / "doc.pdf")
    store = PageStore(tmp_path / "store")
    store.set_page_count(digest, EXTRACTOR, 3)

    def failing_reader(source: Path, pages: list[int] | None):
        if pages == [2]:
            raise RuntimeError("parser worker failed")
        return extract_pdf_isolated(source, pages)

    reader = PageReader(store, reader=failing_reader, chunk_pages=1, max_workers=1)
    result = reader.read(path, digest)

    assert [(page.number, page.kind) for page in result.pages] == [
        (1, "text"),
        (2, "unreadable"),
        (3, "text"),
    ]
    assert result.coverage.unreadable_pages == [2]
    assert reader.failures and reader.failures[0]["pages"] == "2-2"


def test_a_document_that_cannot_be_read_is_recorded(tmp_path: Path) -> None:
    path = tmp_path / "bad.pdf"
    path.write_bytes(b"not a pdf")
    store = PageStore(tmp_path / "store")
    reader = PageReader(store)

    result = reader.read(path, "0" * 64)

    assert result.pages == ()
    assert result.error == "UNREADABLE"
    assert reader.failures and reader.failures[0]["class"] == "CORRUPT"


def test_the_page_map_covers_every_page(tmp_path: Path) -> None:
    path, digest = _three_page_pdf(tmp_path / "doc.pdf")
    reader = PageReader(PageStore(tmp_path / "store"))

    reader.read(path, digest)
    payload = reader.page_map_payload()

    assert payload["summary"]["pages"] == 3
    assert len(payload["pages"]) == 3
    assert {page["file_sha"] for page in payload["pages"]} == {digest}
