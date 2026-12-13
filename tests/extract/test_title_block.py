from __future__ import annotations

from roadster.extract.title_block import extract_title_block


def test_extracts_fields() -> None:
    text = "Drawing No.: D-12\nTitle: Minor Bridge at Km 12+480\nRev: 2\nScale: 1:500\nSheet 3 of 5\nCh. 12+400 to 12+600"
    out = extract_title_block(text)
    assert out["drawing_number"] == "D-12"
    assert out["revision"] == "2"
    assert out["scale"] == "1:500"
    assert out["sheet"] == "3 of 5"


def test_missing_fields_absent() -> None:
    out = extract_title_block("no labelled fields here")
    assert "drawing_number" not in out


def test_a_drawing_number_on_the_title_block_becomes_a_drawing_claim() -> None:
    from roadster.extract.pdf import Page, Word
    from roadster.extract.references import reference_claims

    words = tuple(
        Word(text=text, page=1, bbox=(0.0, 0.0, 1.0, 1.0))
        for text in ["Drawing", "No.", "DR-12", "Sheet", "1", "of", "3"]
    )
    page = Page(number=1, words=words, kind="DIGITAL_TEXT", tables=(), characters=())
    [claim] = reference_claims("doc", "r1", [page])
    assert claim.attribute == "drawing_number"
    assert claim.value_text == "DR-12"
    assert getattr(claim.anchor.location, "page", None) == 1


def test_a_page_without_a_drawing_number_yields_no_claim() -> None:
    from roadster.extract.pdf import Page, Word
    from roadster.extract.references import reference_claims

    words = (Word(text="Traffic", page=1, bbox=(0.0, 0.0, 1.0, 1.0)),)
    page = Page(number=1, words=words, kind="DIGITAL_TEXT", tables=(), characters=())
    assert reference_claims("doc", "r1", [page]) == []
