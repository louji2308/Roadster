"""Decimal quantity reading, including the cases that must abstain."""

from __future__ import annotations

from decimal import Decimal

import pytest
from roadster.ledger.chainage import AMBIGUOUS, MALFORMED, ParseProblem
from roadster.ledger.numbers import read_decimal

READ_CASES: list[tuple[str, str]] = [
    ("1250.50", "1250.50"),
    ("1,250.50", "1250.50"),
    ("1,23,456", "123456"),
    ("12,34,567.25", "1234567.25"),
    ("Rs. 1,800", "1800"),
    ("INR 340.5", "340.5"),
    ("₹ 950", "950"),
    ("340 cum", "340"),
    ("12.5 m", "12.5"),
    ("8 %", "8"),
    ("8%", "8"),
    ("(1,234.50)", "-1234.50"),
    ("-12.5", "-12.5"),
    ("\u2212350", "-350"),
    ("0", "0"),
    ("0.00", "0.00"),
    (".5", "0.5"),
]


@pytest.mark.parametrize(("raw", "expected"), READ_CASES)
def test_read_decimal(raw: str, expected: str) -> None:
    value = read_decimal(raw)
    assert isinstance(value, Decimal)
    assert value == Decimal(expected)


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        ("1.2.3", MALFORMED),
        ("1,2,3", AMBIGUOUS),
        ("12,50", AMBIGUOUS),
        ("12.5.6", MALFORMED),
        ("", MALFORMED),
        ("abc", MALFORMED),
        ("1,234.5,6", AMBIGUOUS),
    ],
)
def test_read_decimal_abstains(raw: str, reason: str) -> None:
    value = read_decimal(raw)
    assert isinstance(value, ParseProblem)
    assert value.reason == reason
    assert value.raw == raw


def test_read_decimal_keeps_sign_on_grouped_negative() -> None:
    value = read_decimal("(2,00,000)")
    assert isinstance(value, Decimal)
    assert value == Decimal("-200000")
