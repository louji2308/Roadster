"""Chainage forms the parser supports read to the same metres (P2-19).

Supported: ``12+480`` with an optional label (``Km``, ``km``, ``Ch.``, ``Chainage``),
``12.480 km``, ``12480 m``, and spans joined by ``to``, ``till``, ``upto``, ``up to``,
``through``, ``-`` or an en dash. ``12.480`` (no unit), ``Km 12/480`` and ``12/480`` are not
supported and must abstain as MALFORMED, never be guessed.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from roadster.ledger.chainage import (
    MALFORMED,
    REVERSED,
    ParseProblem,
    Span,
    parse_chainage,
    parse_span,
    read_chainage,
    read_span,
)

# Chainages in thousandths of a metre: 0 m to 99 999.999 m.
THOUSANDTHS = st.integers(min_value=0, max_value=99_999_999)
LABELS = ["", "Km ", "km ", "Ch. ", "Chainage "]
SEPARATORS = [" to ", " till ", " upto ", " up to ", " through ", " - ", " \u2013 ", "\u2013", "-"]


def _metres(thousandths: int) -> Decimal:
    return Decimal(thousandths) / Decimal(1000)


def _combined(thousandths: int) -> str:
    km, rest = divmod(thousandths, 1_000_000)
    metres, fraction = divmod(rest, 1000)
    if fraction == 0:
        return f"{km}+{metres:03d}"
    return f"{km}+{metres:03d}.{fraction:03d}"


def _km_suffix(thousandths: int) -> str:
    km, fraction = divmod(thousandths, 1_000_000)
    return f"{km}.{fraction:06d} km"


def _m_suffix(thousandths: int) -> str:
    metres, fraction = divmod(thousandths, 1000)
    return f"{metres}.{fraction:03d} m"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("12+480", "12480"),
        ("Km 12+480", "12480"),
        ("Ch. 12+480.500", "12480.500"),
        ("12.480 km", "12480"),
        ("12480 m", "12480"),
    ],
)
def test_documented_forms_read_to_metres(raw: str, expected: str) -> None:
    assert parse_chainage(raw).metres == Decimal(expected)


@settings(max_examples=300, deadline=None)
@given(thousandths=THOUSANDTHS, label=st.sampled_from(LABELS))
def test_combined_form_reads_to_metres(thousandths: int, label: str) -> None:
    assert parse_chainage(f"{label}{_combined(thousandths)}").metres == _metres(thousandths)


@settings(max_examples=300, deadline=None)
@given(thousandths=THOUSANDTHS)
def test_all_supported_forms_agree(thousandths: int) -> None:
    expected = _metres(thousandths)
    for raw in (_combined(thousandths), _km_suffix(thousandths), _m_suffix(thousandths)):
        parsed = parse_chainage(raw)
        assert parsed.metres == expected
        assert isinstance(parsed.metres, Decimal)


@settings(max_examples=300, deadline=None)
@given(
    first=THOUSANDTHS,
    second=THOUSANDTHS,
    separator=st.sampled_from(SEPARATORS),
    start_label=st.sampled_from(LABELS),
    end_label=st.sampled_from(LABELS),
)
def test_span_reads_start_and_end(
    first: int, second: int, separator: str, start_label: str, end_label: str
) -> None:
    start, end = sorted((first, second))
    span = parse_span(f"{start_label}{_combined(start)}{separator}{end_label}{_combined(end)}")
    assert span == Span(_metres(start), _metres(end))


@settings(max_examples=200, deadline=None)
@given(first=THOUSANDTHS, second=THOUSANDTHS)
def test_reversed_span_is_reported_not_guessed(first: int, second: int) -> None:
    if first == second:
        return
    start, end = sorted((first, second), reverse=True)
    problem = read_span(f"{_combined(start)} to {_combined(end)}")
    assert isinstance(problem, ParseProblem)
    assert problem.reason == REVERSED


@pytest.mark.parametrize("raw", ["12.480", "Km 12/480", "12/480"])
def test_unsupported_forms_abstain(raw: str) -> None:
    problem = read_chainage(raw)
    assert isinstance(problem, ParseProblem)
    assert problem.reason == MALFORMED
