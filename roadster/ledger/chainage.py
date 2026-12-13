"""Exact (Decimal) chainage parsing, formatting and span grammar.

Chainage is a distance marker on the road: ``Km 12+340`` is 12 km and 340 m from the
project datum, i.e. 12340 m. Roadster never represents a chainage as ``float`` — a
0.1 m reading error at chainage level would propagate into every quantity that hangs
off it. Anything that cannot be read without guessing raises :class:`ChainageError`
with a machine-readable reason so callers can abstain (AGENTS §2.2) instead of
inventing a value.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal, InvalidOperation

METRES_PER_KM = Decimal(1000)

# Reasons that end up on an INCONCLUSIVE claim or an UNREADABLE cell.
MALFORMED = "MALFORMED"
AMBIGUOUS = "AMBIGUOUS"
REVERSED = "REVERSED"
OUT_OF_RANGE = "OUT_OF_RANGE"


class ChainageError(ValueError):
    """A chainage token could not be read deterministically."""

    def __init__(self, reason: str, raw: str, detail: str = "") -> None:
        self.reason = reason
        self.raw = raw
        self.detail = detail
        super().__init__(f"{reason}: {raw!r}" + (f" ({detail})" if detail else ""))


# ``12+340`` / ``12 + 340`` / ``12+340.5``. The metre field is allowed to overflow so
# that ``12+1340`` reaches the >= 1000 check and is reported AMBIGUOUS, not MALFORMED.
_COMBINED = re.compile(r"^(?P<km>\d{1,4})\s*\+\s*(?P<metres>\d{1,5}(?:[.,]\d+)?)$")
# ``12.34 km`` / ``12340 m``
_KM_SUFFIX = re.compile(r"^(?P<km>\d{1,5}(?:[.,]\d+)?)\s*km$", re.IGNORECASE)
_M_SUFFIX = re.compile(r"^(?P<metres>\d{1,7}(?:[.,]\d+)?)\s*m(?:et(?:er|re)s?)?$", re.IGNORECASE)

# Leading labels that carry no information once the unit is known.
_LABEL = re.compile(
    r"^(?:chainage|chain\.?|ch\.?|kilomet(?:er|re)\s*(?:no\.?|post)?|km\s*(?:no\.?|post)?)\s*[.:#-]?\s*",
    re.IGNORECASE,
)
_SPAN_SEPARATOR = re.compile(
    # The two dashes are real separators in Indian schedule text, not typos.
    r"\s*(?:to|till|upto|up\s+to|through|–|—|~|-)\s*",  # noqa: RUF001
    re.IGNORECASE,
)
_DASHES = {0x2013: "-", 0x2014: "-", 0x2212: "-", 0x00A0: " "}


def _clean(raw: str) -> str:
    text = raw.translate(_DASHES).strip()
    text = re.sub(r"\s+", " ", text)
    text = text.rstrip(" .,;:")
    # A chainage is never negative; a leading minus means malformed, not zero.
    return text


def _decimal(text: str, raw: str) -> Decimal:
    if "," in text:
        # "12,340" is 12340 in one office and 12.340 in another. Never guess.
        raise ChainageError(AMBIGUOUS, raw, "thousands/decimal separator is ambiguous")
    try:
        return Decimal(text)
    except InvalidOperation as exc:  # pragma: no cover - guarded by the regexes
        raise ChainageError(MALFORMED, raw, "not a decimal") from exc


@dataclass(frozen=True, order=True, slots=True)
class Chainage:
    """A chainage held as exact metres from the project datum."""

    metres: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.metres, Decimal):
            raise TypeError("chainage metres must be Decimal, never float")
        if self.metres < 0:
            raise ChainageError(OUT_OF_RANGE, str(self.metres), "negative chainage")

    @property
    def km(self) -> Decimal:
        return self.metres / METRES_PER_KM

    def __str__(self) -> str:
        return format_chainage(self.metres)


def parse_chainage(raw: str) -> Chainage:
    """Read one chainage token; raise :class:`ChainageError` rather than guess."""

    if not isinstance(raw, str):
        raise ChainageError(MALFORMED, str(raw), "not text")
    text = _clean(raw)
    if not text:
        raise ChainageError(MALFORMED, raw, "empty")

    current = text
    # Strip any number of leading labels ("Chainage Km", "Ch.", ...).
    for _ in range(3):
        stripped = _LABEL.sub("", current, count=1).strip()
        if stripped == current:
            break
        current = stripped

    match = _COMBINED.match(current)
    if match:
        km = _decimal(match.group("km"), raw)
        metres = _decimal(match.group("metres"), raw)
        if metres >= METRES_PER_KM:
            # "12+1340" cannot be 13+340 without guessing the author's intent.
            raise ChainageError(AMBIGUOUS, raw, "metres field >= 1000")
        return Chainage(km * METRES_PER_KM + metres)

    match = _KM_SUFFIX.match(current)
    if match:
        return Chainage(_decimal(match.group("km"), raw) * METRES_PER_KM)

    match = _M_SUFFIX.match(current)
    if match:
        return Chainage(_decimal(match.group("metres"), raw))

    raise ChainageError(MALFORMED, raw, "no chainage pattern matched")


def format_chainage(metres: Decimal) -> str:
    """Render metres as the canonical ``Km 12+340`` form."""

    if not isinstance(metres, Decimal):
        raise TypeError("chainage metres must be Decimal, never float")
    if metres < 0:
        raise ChainageError(OUT_OF_RANGE, str(metres), "negative chainage")
    whole_km = (metres / METRES_PER_KM).to_integral_value(rounding=ROUND_FLOOR)
    remainder = metres - whole_km * METRES_PER_KM
    text = format(remainder.normalize(), "f")
    if "." in text:
        integer, fraction = text.split(".", 1)
        return f"Km {int(whole_km)}+{integer.zfill(3)}.{fraction}"
    return f"Km {int(whole_km)}+{text.zfill(3)}"


@dataclass(frozen=True, slots=True)
class Span:
    """A chainage interval, ``start_m`` to ``end_m`` inclusive of the endpoints."""

    start_m: Decimal
    end_m: Decimal

    def __post_init__(self) -> None:
        if self.end_m < self.start_m:
            raise ChainageError(REVERSED, f"{self.start_m}-{self.end_m}", "end before start")

    @property
    def length_m(self) -> Decimal:
        return self.end_m - self.start_m

    def __str__(self) -> str:
        return f"{format_chainage(self.start_m)} to {format_chainage(self.end_m)}"


def order_problem(start_m: Decimal, end_m: Decimal) -> str | None:
    """Why a chainage range cannot be used as a range, or None when it runs forward.

    A range whose end is before its start runs backwards; one whose end equals its start has no
    length. Callers abstain on either and say so, instead of dropping the range without a message.
    """

    if end_m < start_m:
        return (
            f"runs backwards: it ends at {format_chainage(end_m)} before it starts at "
            f"{format_chainage(start_m)}"
        )
    if end_m == start_m:
        return f"has zero length: it starts and ends at {format_chainage(start_m)}"
    return None


def parse_span(raw: str) -> Span:
    """Read ``Km 12+300 to 15+120`` (or hyphen / en dash / ``upto``) as a :class:`Span`."""

    if not isinstance(raw, str):
        raise ChainageError(MALFORMED, str(raw), "not text")
    text = _clean(raw)
    parts = _SPAN_SEPARATOR.split(text)
    if len(parts) != 2 or not all(part.strip() for part in parts):
        raise ChainageError(
            AMBIGUOUS if len(parts) > 2 else MALFORMED,
            raw,
            "span needs exactly two chainages",
        )
    start = parse_chainage(parts[0])
    end = parse_chainage(parts[1])
    return Span(start.metres, end.metres)


@dataclass(frozen=True, slots=True)
class ParseProblem:
    """A parse that abstained: what was read, why, and which reason code to record."""

    reason: str
    raw: str
    detail: str = ""


def read_chainage(raw: str) -> Chainage | ParseProblem:
    """Non-raising variant for extraction pipelines: abstain instead of crashing."""

    try:
        return parse_chainage(raw)
    except ChainageError as exc:
        return ParseProblem(exc.reason, exc.raw, exc.detail)


# Bare forms that carry no unit. They read as chainage only when the column header says so.
_KM_DOT_METRES = re.compile(r"^\s*(?:km\s*)?(\d+)\.(\d{3})\s*$", re.IGNORECASE)
_KM_SLASH_METRES = re.compile(r"^\s*(?:km\s*)?(\d+)/(\d{3})\s*$", re.IGNORECASE)


def read_chainage_in_context(text: str, header_is_chainage: bool) -> Chainage | ParseProblem:
    """Read a cell; the column header is the only evidence that a bare form is a chainage.

    With a chainage header, ``12.480``, ``Km 12.480``, ``Km 12/480`` and ``12/480`` read as 12 km 480 m
    (12480 m). Otherwise, and for every other form, this is :func:`read_chainage`.
    """

    if header_is_chainage and isinstance(text, str):
        match = _KM_DOT_METRES.match(text) or _KM_SLASH_METRES.match(text)
        if match:
            km, metres = match.groups()
            return Chainage(Decimal(km) * METRES_PER_KM + Decimal(metres))
    return read_chainage(text)


def read_span(raw: str) -> Span | ParseProblem:
    """Non-raising variant of :func:`parse_span`."""

    try:
        return parse_span(raw)
    except ChainageError as exc:
        return ParseProblem(exc.reason, exc.raw, exc.detail)


def within_tolerance(left: Decimal, right: Decimal, tolerance_m: Decimal) -> bool:
    """True when two chainages agree inside an explicit tolerance (never scaled)."""

    if tolerance_m < 0:
        raise ValueError("tolerance must be >= 0")
    return abs(left - right) <= tolerance_m
