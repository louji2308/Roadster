"""Chainage forms: one location written six ways reads as one value (TODO P2-19).

Bare forms (``12.480``, ``12/480``, ``Km 12/480``) are read only beside a chainage header, per the
P2-30 decision: without that evidence they abstain rather than guess.
"""

from __future__ import annotations

from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st
from roadster.ledger.chainage import (
    Chainage,
    parse_chainage,
    parse_span,
    read_chainage,
    read_chainage_in_context,
)

KM = st.integers(min_value=0, max_value=99)
METRES = st.integers(min_value=0, max_value=999)


def _metres(km: int, metres: int) -> Decimal:
    return Decimal(km) * Decimal(1000) + Decimal(metres)


@settings(max_examples=1000, deadline=None)
@given(KM, METRES)
def test_the_unambiguous_forms_read_the_same_metres(km: int, metres: int) -> None:
    expected = _metres(km, metres)

    assert parse_chainage(f"{km}+{metres:03d}").metres == expected
    assert parse_chainage(f"Km {km}+{metres:03d}").metres == expected
    assert parse_chainage(f"Ch. {km}+{metres:03d}").metres == expected
    assert parse_chainage(f"{km}+{metres:03d}.500").metres == expected + Decimal("0.500")


@settings(max_examples=1000, deadline=None)
@given(KM, METRES)
def test_bare_forms_read_the_same_metres_beside_a_chainage_header(km: int, metres: int) -> None:
    expected = _metres(km, metres)

    for text in (f"{km}.{metres:03d}", f"{km}/{metres:03d}", f"Km {km}/{metres:03d}"):
        parsed = read_chainage_in_context(text, header_is_chainage=True)
        assert isinstance(parsed, Chainage), text
        assert parsed.metres == expected


@settings(max_examples=1000, deadline=None)
@given(KM, METRES)
def test_bare_forms_still_abstain_without_a_chainage_header(km: int, metres: int) -> None:
    for text in (f"{km}.{metres:03d}", f"{km}/{metres:03d}"):
        assert not isinstance(read_chainage(text), Chainage), text
        assert not isinstance(read_chainage_in_context(text, header_is_chainage=False), Chainage)


@settings(max_examples=1000, deadline=None)
@given(KM, METRES, st.integers(min_value=0, max_value=99))
def test_every_range_separator_reads_the_same_span(km: int, metres: int, end_km: int) -> None:
    start = _metres(km, metres)
    end = max(start, _metres(end_km, 0))
    first = f"{km}+{metres:03d}"
    last = f"Km {end_km}+000" if end > start else f"{km}+{metres:03d}"

    for separator in (" to ", " – ", " - ", " upto "):  # noqa: RUF001 - the en dash is real text
        span = parse_span(first + separator + last)
        assert span.start_m == start, separator
        assert span.end_m == end, separator
