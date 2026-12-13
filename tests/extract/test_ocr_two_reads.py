"""D-52 / P10-05: a scanned page is read by two local OCR engines; each read is labelled separately.

All words are built in code. The engines are replaced by fakes, so the tests run without Tesseract
or PaddleOCR and need no document content.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from roadster.extract import ocr
from roadster.extract.pdf import Page, Word
from roadster.pipeline.extract import _ocr_read_claims, _page_reason

DOCUMENT: Any = SimpleNamespace(id="doc", revision="r1", type=SimpleNamespace(value="REPORT"))


def _words(*texts: str) -> tuple[Word, ...]:
    return tuple(Word(text=text, page=1, bbox=(0.0, 0.0, 1.0, 1.0)) for text in texts)


def _scanned(primary: tuple[Word, ...], second: tuple[Word, ...], engine: str, errors: tuple[str, ...]) -> Page:
    return Page(
        number=1,
        words=primary,
        kind="text",
        tables=(),
        characters=primary,
        ocr=True,
        ocr_engine=engine,
        second_words=second,
        ocr_errors=errors,
    )


def test_two_agreeing_reads_give_two_claims_labelled_by_engine() -> None:
    words = _words("Drawing", "No.", "DR-12")
    page = _scanned(words, words, ocr.PRIMARY_ENGINE, ())

    claims = _ocr_read_claims(DOCUMENT, page)

    assert sorted(claim.anchor.extractor for claim in claims) == sorted(
        [ocr.PRIMARY_ENGINE, ocr.SECOND_ENGINE]
    )
    assert len({claim.id for claim in claims}) == 2
    assert {claim.value_text for claim in claims} == {"DR-12"}
    assert _page_reason(page) is None


def test_when_only_the_second_engine_read_the_page_it_is_labelled_as_that_engine() -> None:
    words = _words("Drawing", "No.", "DR-12")
    page = _scanned(words, (), ocr.SECOND_ENGINE, ("tesseract-ocr failed: RuntimeError",))

    claims = _ocr_read_claims(DOCUMENT, page)

    assert [claim.anchor.extractor for claim in claims] == [ocr.SECOND_ENGINE]
    assert _page_reason(page) == "single OCR read: tesseract-ocr failed: RuntimeError"


def test_a_single_read_is_recorded_on_the_read_unit_not_hidden() -> None:
    words = _words("Drawing", "No.", "DR-12")
    page = _scanned(words, (), ocr.PRIMARY_ENGINE, ("paddle-ocr failed: ImportError",))

    assert _page_reason(page) == "single OCR read: paddle-ocr failed: ImportError"


def test_both_engines_failing_leaves_the_page_unread_with_both_reasons(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("engine unavailable")

    monkeypatch.setattr(ocr, "_render", lambda *_args, **_kwargs: object())
    monkeypatch.setattr(ocr, "_tesseract_words", fail)
    monkeypatch.setattr(ocr, "_paddle_words", fail)

    reads = ocr.ocr_pdf_page_reads(SimpleNamespace(), 1)  # type: ignore[arg-type]

    assert reads.primary == () and reads.second == ()
    assert reads.errors == (
        "tesseract-ocr failed: RuntimeError",
        "paddle-ocr failed: RuntimeError",
    )


def test_a_failed_first_engine_does_not_stop_the_second_read(monkeypatch: pytest.MonkeyPatch) -> None:
    second = _words("Km", "12+340")

    def tesseract_fails(*_args: object, **_kwargs: object) -> None:
        raise ValueError("no binary")

    monkeypatch.setattr(ocr, "_render", lambda *_args, **_kwargs: object())
    monkeypatch.setattr(ocr, "_tesseract_words", tesseract_fails)
    monkeypatch.setattr(ocr, "_paddle_words", lambda *_args, **_kwargs: list(second))

    reads = ocr.ocr_pdf_page_reads(SimpleNamespace(), 1)  # type: ignore[arg-type]

    assert reads.primary == ()
    assert reads.second == second
    assert reads.errors == ("tesseract-ocr failed: ValueError",)
