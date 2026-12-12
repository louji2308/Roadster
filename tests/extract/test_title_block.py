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
