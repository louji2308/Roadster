from __future__ import annotations

from roadster.extract.vision import corroborated


def test_corroborated_requires_ocr_match() -> None:
    assert corroborated("12.5", "12.5") is True
    assert corroborated("12.5", "12.6") is False
    assert corroborated("12.5", None) is False
    assert corroborated(None, "12.5") is False
