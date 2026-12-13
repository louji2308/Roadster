"""P11-04: the vocabulary is parsed once, lookups are remembered, and the pruned fuzzy search equals the full one."""

from __future__ import annotations

import difflib
import random

from roadster.match.canonical import (
    MIN_SIMILARITY_LENGTH,
    SIMILARITY_THRESHOLD,
    CanonicalVocabulary,
    load_vocabulary,
)


def _full_scan(vocabulary: CanonicalVocabulary, observed: str) -> str | None:
    """The fuzzy fallback exactly as it was before pruning: every key, full ratio."""
    if len(observed) < MIN_SIMILARITY_LENGTH:
        return None
    best = 0.0
    winners: set[str] = set()
    for key, name in vocabulary._index.items():
        if len(key) < MIN_SIMILARITY_LENGTH:
            continue
        score = difflib.SequenceMatcher(None, observed, key).ratio()
        if score < SIMILARITY_THRESHOLD:
            continue
        if score > best:
            best, winners = score, {name}
        elif score == best:
            winners.add(name)
    return winners.pop() if len(winners) == 1 else None


def _typo(text: str, rng: random.Random) -> str:
    chars = list(text)
    for _ in range(rng.randint(0, 3)):
        if not chars:
            break
        position = rng.randrange(len(chars))
        action = rng.choice(("drop", "swap", "double", "replace", "insert"))
        if action == "drop":
            del chars[position]
        elif action == "swap" and position + 1 < len(chars):
            chars[position], chars[position + 1] = chars[position + 1], chars[position]
        elif action == "double":
            chars.insert(position, chars[position])
        elif action == "replace":
            chars[position] = rng.choice("abcdefghijklmnopqrstuvwxyz")
        else:
            chars.insert(position, rng.choice("abcdefghijklmnopqrstuvwxyz"))
    return "".join(chars)


def test_pruned_similarity_equals_the_full_scan() -> None:
    vocabulary = load_vocabulary()
    rng = random.Random(20261213)
    keys = list(vocabulary._index)
    checked = 0
    for _ in range(1500):
        observed = _typo(rng.choice(keys), rng)
        assert vocabulary._by_similarity(observed) == _full_scan(vocabulary, observed), observed
        checked += 1
    assert checked == 1500


def test_the_default_vocabulary_is_parsed_once() -> None:
    assert load_vocabulary() is load_vocabulary()


def test_a_lookup_is_remembered_and_stays_the_same() -> None:
    vocabulary = load_vocabulary()
    first = vocabulary.lookup("Chainage (km)")
    assert vocabulary.lookup("Chainage (km)") is first
    assert vocabulary.lookup("zzzz unknown header") is None
    assert vocabulary.lookup("zzzz unknown header") is None
