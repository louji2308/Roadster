"""Table-driven chainage parser/formatter cases (L1B acceptance: >= 40 cases)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from roadster.ledger.chainage import (
    AMBIGUOUS,
    MALFORMED,
    OUT_OF_RANGE,
    REVERSED,
    Chainage,
    ChainageError,
    format_chainage,
    parse_chainage,
    parse_span,
    read_chainage,
    read_span,
    within_tolerance,
)

PARSE_CASES: list[tuple[str, str]] = [
    ("Km 12+340", "12340"),
    ("km 12+340", "12340"),
    ("KM. 12+340", "12340"),
    ("12+340", "12340"),
    ("12 + 340", "12340"),
    ("Chainage 12+340", "12340"),
    ("CH 12+340", "12340"),
    ("Ch. 12+340", "12340"),
    ("Chainage: Km 12+340", "12340"),
    ("Kilometre 12+340", "12340"),
    ("Km 0+000", "0"),
    ("0+000", "0"),
    ("Km 0+999", "999"),
    ("Km 1500+000", "1500000"),
    ("12.340 km", "12340"),
    ("12.34 km", "12340"),
    ("12.340km", "12340"),
    ("0.05 km", "50"),
    ("12340 m", "12340"),
    ("12340m", "12340"),
    ("340 metres", "340"),
    ("12.5 m", "12.5"),
    ("Km 12+340.5", "12340.5"),
    ("Km 1+000", "1000"),
    ("Km 100+050", "100050"),
    ("  Km   12+340  ", "12340"),
    ("Km 12+340,", "12340"),
]

FORMAT_CASES: list[tuple[str, str]] = [
    ("0", "Km 0+000"),
    ("340", "Km 0+340"),
    ("999", "Km 0+999"),
    ("1000", "Km 1+000"),
    ("12340", "Km 12+340"),
    ("12340.5", "Km 12+340.5"),
    ("1500000", "Km 1500+000"),
    ("50", "Km 0+050"),
    ("12345.75", "Km 12+345.75"),
]

ERROR_CASES: list[tuple[str, str]] = [
    ("", MALFORMED),
    ("   ", MALFORMED),
    ("12+1340", AMBIGUOUS),
    ("1+2340", AMBIGUOUS),
    ("12,340 m", AMBIGUOUS),
    ("abc", MALFORMED),
    ("Km", MALFORMED),
    ("12+", MALFORMED),
    ("+340", MALFORMED),
    ("12.340", MALFORMED),
    ("Km 12+340 to", MALFORMED),
    ("-12+340", MALFORMED),
]

SPAN_CASES: list[tuple[str, str, str]] = [
    ("Km 12+300 to 15+120", "12300", "15120"),
    ("12+300 - 15+120", "12300", "15120"),
    ("Km 12+300 \u2013 15+120", "12300", "15120"),
    ("Km 12+300 \u2014 15+120", "12300", "15120"),
    ("Km 12+300 upto Km 15+120", "12300", "15120"),
    ("CH 12+300 TO 15+120", "12300", "15120"),
    ("Chainage 12+300 to 15+120", "12300", "15120"),
    ("Km 0+000 to 0+500", "0", "500"),
    ("12.300 km to 15.120 km", "12300", "15120"),
    ("Km 12+300 ~ 15+120", "12300", "15120"),
    ("Km 12+300 to 12+300", "12300", "12300"),
]

SPAN_ERRORS: list[tuple[str, str]] = [
    ("Km 15+120 to 12+300", REVERSED),
    ("12+300", MALFORMED),
    ("", MALFORMED),
    ("12+300 to 15+120 to 16+000", AMBIGUOUS),
    ("to 15+120", MALFORMED),
]


@pytest.mark.parametrize(("text", "expected"), PARSE_CASES)
def test_parse_chainage(text: str, expected: str) -> None:
    assert parse_chainage(text) == Chainage(Decimal(expected))


@pytest.mark.parametrize(("text", "expected"), PARSE_CASES)
def test_parsed_metres_are_decimal(text: str, expected: str) -> None:
    assert isinstance(parse_chainage(text).metres, Decimal)


@pytest.mark.parametrize(("metres", "expected"), FORMAT_CASES)
def test_format_chainage(metres: str, expected: str) -> None:
    assert format_chainage(Decimal(metres)) == expected


@pytest.mark.parametrize(("metres", "formatted"), FORMAT_CASES)
def test_format_round_trip(metres: str, formatted: str) -> None:
    """parse(format(m)) == m and format(parse(format(m))) == format(m)."""

    assert parse_chainage(formatted).metres == Decimal(metres)
    assert format_chainage(parse_chainage(formatted).metres) == formatted


@pytest.mark.parametrize(("text", "expected"), PARSE_CASES)
def test_parse_then_format_is_canonical(text: str, expected: str) -> None:
    assert format_chainage(parse_chainage(text).metres) == format_chainage(Decimal(expected))


@pytest.mark.parametrize(("text", "reason"), ERROR_CASES)
def test_chainage_abstains(text: str, reason: str) -> None:
    with pytest.raises(ChainageError) as excinfo:
        parse_chainage(text)
    assert excinfo.value.reason == reason


@pytest.mark.parametrize(("text", "start", "end"), SPAN_CASES)
def test_parse_span(text: str, start: str, end: str) -> None:
    span = parse_span(text)
    assert (span.start_m, span.end_m) == (Decimal(start), Decimal(end))


def test_span_length() -> None:
    assert parse_span("Km 12+300 to 15+120").length_m == Decimal("2820")


@pytest.mark.parametrize(("text", "reason"), SPAN_ERRORS)
def test_span_abstains(text: str, reason: str) -> None:
    with pytest.raises(ChainageError) as excinfo:
        parse_span(text)
    assert excinfo.value.reason == reason


def test_read_chainage_returns_problem_not_exception() -> None:
    problem = read_chainage("twelve")
    assert not isinstance(problem, Chainage)
    assert problem.reason == MALFORMED


def test_read_span_returns_problem_not_exception() -> None:
    problem = read_span("12+300 to")
    assert getattr(problem, "reason", None) == MALFORMED


def test_chainage_rejects_float() -> None:
    with pytest.raises(TypeError):
        Chainage(12.3)  # type: ignore[arg-type]


def test_chainage_rejects_negative() -> None:
    with pytest.raises(ChainageError) as excinfo:
        Chainage(Decimal("-1"))
    assert excinfo.value.reason == OUT_OF_RANGE


def test_tolerance() -> None:
    assert within_tolerance(Decimal("1000"), Decimal("1000.5"), Decimal("0.5"))
    assert not within_tolerance(Decimal("1000"), Decimal("1001"), Decimal("0.5"))
    with pytest.raises(ValueError):
        within_tolerance(Decimal("0"), Decimal("0"), Decimal("-1"))


def test_no_float_quantities_in_module() -> None:
    """§2.2: chainage code must not contain a float literal."""

    import ast

    path = Path(__file__).resolve().parents[2] / "roadster/ledger/chainage.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    floats = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, float)
    ]
    assert floats == []
