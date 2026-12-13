"""P11-03: the page fingerprint from distinct words equals one vote per occurrence."""

from __future__ import annotations

from hashlib import sha256

from roadster.extract.pdf import Page, Word
from roadster.pagemap.map import simhash


def _reference(texts: list[str]) -> str | None:
    if not texts:
        return None
    vector = [0] * 64
    for text in texts:
        digest = sha256(text.encode("utf-8")).digest()
        for bit in range(64):
            if digest[bit // 8] >> (bit % 8) & 1:
                vector[bit] += 1
            else:
                vector[bit] -= 1
    value = 0
    for bit, weight in enumerate(vector):
        if weight > 0:
            value |= 1 << bit
    return f"{value:016x}"


def _page(texts: list[str]) -> Page:
    words = tuple(Word(text=t, page=1, bbox=(0.0, 0.0, 1.0, 1.0)) for t in texts)
    return Page(number=1, words=words, kind="text", tables=(), characters=())


def test_fingerprint_equals_the_per_occurrence_vote() -> None:
    cases = [
        [],
        ["a"],
        ["chainage", "km", "chainage", "km", "chainage", "width", "m", "m", "m", "m"],
        [f"w{i % 17}" for i in range(500)],
        ["same"] * 40 + ["other"] * 40,  # exact ties
    ]
    for texts in cases:
        assert simhash(_page(texts)) == _reference(texts)
