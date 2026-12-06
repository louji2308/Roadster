"""Empty-state token classification (L1B MUST: empty states)."""

from __future__ import annotations

import pytest

from contracts.models import EmptyState
from roadster.ledger.empty import (
    classify_empty,
    empty_state_or_blank,
    is_blank,
    normalise_token,
)

CASES: list[tuple[str, EmptyState | None]] = [
    ("-", EmptyState.NIL),
    ("--", EmptyState.NIL),
    ("NIL", EmptyState.NIL),
    ("nil", EmptyState.NIL),
    ("None", EmptyState.NIL),
    ("N/A", EmptyState.NIL),
    ("n.a.", EmptyState.NIL),
    ("Not applicable", EmptyState.NIL),
    ("\u2014", EmptyState.NIL),
    ("missing", EmptyState.MISSING),
    ("Not Available", EmptyState.MISSING),
    ("to be provided", EmptyState.MISSING),
    ("TBP", EmptyState.MISSING),
    ("illegible", EmptyState.UNREADABLE),
    ("???", EmptyState.UNREADABLE),
    ("#REF!", EmptyState.UNREADABLE),
    ("Image only", EmptyState.UNREADABLE),
    ("not supplied", EmptyState.NOT_SUPPLIED),
    ("Not enclosed", EmptyState.NOT_SUPPLIED),
    ("340", None),
    ("0.00", None),
    ("Km 12+340", None),
    ("Nil amount", None),
    ("", None),
    ("   ", None),
]


@pytest.mark.parametrize(("token", "expected"), CASES)
def test_classify_empty(token: str, expected: EmptyState | None) -> None:
    assert classify_empty(token) == expected


def test_blank_is_missing_not_zero() -> None:
    assert empty_state_or_blank("") == EmptyState.MISSING
    assert empty_state_or_blank("   ") == EmptyState.MISSING


def test_explicit_tokens_win_over_blank_rule() -> None:
    assert empty_state_or_blank(" NIL ") == EmptyState.NIL
    assert empty_state_or_blank("unreadable") == EmptyState.UNREADABLE


def test_value_cell_is_not_empty() -> None:
    assert empty_state_or_blank("12.50") is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("  Not   Available ", "not available"), ("NIL", "nil"), ("#REF!", "#ref!")],
)
def test_normalise_token(raw: str, expected: str) -> None:
    assert normalise_token(raw) == expected


def test_is_blank() -> None:
    assert is_blank(" \t ")
    assert not is_blank("-")
