"""Property test: chainage format → parse → format is stable (L1B MUST, 200 examples)."""

from __future__ import annotations

from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st
from roadster.ledger.chainage import (
    METRES_PER_KM,
    format_chainage,
    parse_chainage,
    parse_span,
)

# Real chainages: 0 m to 3 000 km, exact to 0.001 m. Nothing here should ever need to
# round, so a format/parse cycle must return the same Decimal, not merely a close one.
METRES = st.decimals(
    min_value=Decimal("0"),
    max_value=Decimal("3000000"),
    places=3,
    allow_nan=False,
    allow_infinity=False,
)


@settings(max_examples=200, deadline=None)
@given(metres=METRES)
def test_format_parse_round_trip(metres: Decimal) -> None:
    rendered = format_chainage(metres)
    parsed = parse_chainage(rendered)
    assert parsed.metres == metres
    assert format_chainage(parsed.metres) == rendered
    assert isinstance(parsed.metres, Decimal)


@settings(max_examples=200, deadline=None)
@given(metres=METRES)
def test_km_and_combined_forms_agree(metres: Decimal) -> None:
    km = metres / METRES_PER_KM
    assert parse_chainage(f"{format(km.normalize(), 'f')} km").metres == metres
    assert parse_chainage(format_chainage(metres)).metres == metres


@settings(max_examples=200, deadline=None)
@given(
    start=METRES, length=st.decimals(min_value=Decimal("0"), max_value=Decimal("50000"), places=3)
)
def test_span_round_trip(start: Decimal, length: Decimal) -> None:
    end = start + length
    span = parse_span(f"{format_chainage(start)} to {format_chainage(end)}")
    assert span.start_m == start
    assert span.end_m == end
    assert span.length_m == length


@settings(max_examples=200, deadline=None)
@given(metres=METRES)
def test_formatted_chainage_is_canonical(metres: Decimal) -> None:
    rendered = format_chainage(metres)
    assert rendered.startswith("Km ")
    kilometres, metres_part = rendered[3:].split("+")
    assert int(metres_part.split(".")[0]) < 1000
    assert len(metres_part.split(".")[0]) == 3
    assert int(kilometres) >= 0
