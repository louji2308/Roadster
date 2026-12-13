"""Stated values read from running text on text-only PDF pages (P3-24).

Table cells are read by the table path. A value stated in a sentence, such as
``Project length 12.5 km``, is read here: each match of a label in ``registry/patterns.yaml``
becomes one claim anchored to the words it covers. A label whose value does not parse becomes
an UNREADABLE claim that keeps the raw text, never a guess (AGENTS 2.6). Numbers are read with
``Decimal`` only.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, EmptyState, PdfLocation

from roadster.extract.pdf import Page, Word
from roadster.ledger.chainage import ParseProblem, read_chainage, read_span
from roadster.ledger.confidence import EXACT_TEXT, TEXT_WITHOUT_POSITION
from roadster.ledger.keys import document_local_key
from roadster.ledger.numbers import read_decimal
from roadster.ledger.stations import STATION_EQUATION
from roadster.match.patterns import pattern

EXTRACTOR = "pdfplumber-text"
LINE_TOLERANCE = 3.0
WORD_GAP = 12.0
PROJECT = "PROJECT"
_NO_BOX = (0.0, 0.0, 0.0, 0.0)
_STATION = r"(?:km\s*)?\d{1,4}\s*\+\s*\d{1,3}(?:\.\d+)?"
_STATION_EQUATION = re.compile(
    rf"^station\s+equation\s*:\s*existing\s+(?P<existing>{_STATION})\s*=\s*"
    rf"(?:design|proposed)\s+(?P<design>{_STATION})\s*\.?$",
    re.IGNORECASE,
)
_PROJECT_DESIGN_LIMITS = re.compile(
    r"^project\s+design\s+chainage\s+limits?\s*:\s*(?P<value>.+)$", re.IGNORECASE
)


@dataclass(frozen=True)
class _Label:
    pattern_id: str
    attribute: str
    entity_type: str
    unit: str | None
    shape: re.Pattern[str] | None


_LABELS = (
    _Label(
        "project_length_prose",
        "project_length_km",
        PROJECT,
        "km",
        re.compile(r"(?P<number>\d[\d,.]*)\s*km", re.IGNORECASE),
    ),
    _Label(
        "design_speed_prose",
        "design_speed",
        "document",
        "kmph",
        re.compile(r"(?P<number>\d[\d,.]*)\s*(?:kmph|km/h|kmh)", re.IGNORECASE),
    ),
    _Label("chainage_limits_prose", "chainage_limits", "document", None, None),
    _Label(
        "structure_count_prose",
        "structure_count",
        "document",
        None,
        re.compile(r"(?P<number>\d{1,4})"),
    ),
    _Label("lanes_prose", "lanes", "document", None, re.compile(r"(?P<number>\d{1,2})")),
)


@dataclass(frozen=True)
class _Line:
    text: str
    words: tuple[Word, ...]
    starts: tuple[int, ...]


def _line(words: list[Word]) -> _Line:
    text = ""
    starts: list[int] = []
    for word in words:
        starts.append(len(text))
        text += word.text + " "
    return _Line(text=text.rstrip(), words=tuple(words), starts=tuple(starts))


def printed_lines(words: Iterable[Word]) -> list[_Line]:
    """Words grouped into printed lines, split where the horizontal gap says two columns."""

    rows: list[list[Word]] = []
    for word in sorted(words, key=lambda w: (w.bbox[1], w.bbox[0])):
        if rows and abs(word.bbox[1] - rows[-1][0].bbox[1]) <= LINE_TOLERANCE:
            rows[-1].append(word)
        else:
            rows.append([word])
    lines: list[_Line] = []
    for row in rows:
        segment: list[Word] = []
        for word in sorted(row, key=lambda w: w.bbox[0]):
            if segment and word.bbox[0] - segment[-1].bbox[2] > WORD_GAP:
                lines.append(_line(segment))
                segment = []
            segment.append(word)
        if segment:
            lines.append(_line(segment))
    return lines


def _covered(line: _Line, start: int, end: int) -> list[Word]:
    return [
        word
        for word, at in zip(line.words, line.starts, strict=True)
        if at < end and at + len(word.text) > start
    ]


def _union(words: list[Word]) -> tuple[float, float, float, float] | None:
    if not words:
        return None
    return (
        min(word.bbox[0] for word in words),
        min(word.bbox[1] for word in words),
        max(word.bbox[2] for word in words),
        max(word.bbox[3] for word in words),
    )


def _number(label: _Label, value: str) -> Decimal | None:
    if label.shape is None:
        return None
    found = label.shape.fullmatch(value)
    if found is None:
        return None
    read = read_decimal(found.group("number"))
    return read if isinstance(read, Decimal) else None


def _claim_id(
    doc_id: str, revision: str, page: int, bbox: tuple[float, ...], start: int, attribute: str
) -> str:
    parts = [doc_id, revision, str(page), repr(bbox), attribute, str(start)]
    return sha256("\0".join(parts).encode("utf-8")).hexdigest()


def line_anchor(doc_id: str, revision: str, page: int, line: _Line, match: re.Match[str]) -> Anchor:
    box = _union(_covered(line, match.start(), match.end()))
    return Anchor(
        doc_id=doc_id,
        revision=revision,
        location=PdfLocation(page=page, bbox=box or _NO_BOX),
        extractor=EXTRACTOR,
        confidence=EXACT_TEXT if box else TEXT_WITHOUT_POSITION,
    )


def _introduces_value(match: re.Match[str]) -> bool:
    """A label states a value when a colon or equals sign follows it, or a digit starts the value.

    A bare noun such as ``2 lanes`` or ``lanes of traffic`` is narrative, not a stated value.
    """

    value = match.group("value").strip()
    prefix = match.string[match.start() : match.start("value")]
    return ":" in prefix or "=" in prefix or value[:1].isdigit()


def _claim(
    doc_id: str,
    revision: str,
    page: int,
    line: _Line,
    match: re.Match[str],
    label: _Label,
) -> Claim:
    value = match.group("value").strip()
    anchor = line_anchor(doc_id, revision, page, line, match)
    assert isinstance(anchor.location, PdfLocation)
    bbox = anchor.location.bbox
    if label.shape is None:
        decimal = None
        readable = bool(value) and not isinstance(read_span(value), ParseProblem)
    else:
        decimal = _number(label, value)
        readable = decimal is not None
    entity_key = (
        PROJECT
        if label.entity_type == PROJECT
        else document_local_key(doc_id, f"p{page}", str(bbox))
    )
    return Claim(
        id=_claim_id(doc_id, revision, page, bbox, match.start(), label.attribute),
        entity_type=label.entity_type,
        entity_key=entity_key,
        attribute=label.attribute,
        literal=value or match.group(0).strip(),
        value_decimal=decimal,
        value_text=value if readable and decimal is None else None,
        unit=label.unit if readable else None,
        basis=Basis.UNKNOWN,
        anchor=anchor,
        empty_state=None if readable else EmptyState.UNREADABLE,
        reason=(
            None
            if readable
            else f"{label.attribute.replace('_', ' ')} {value or match.group(0).strip()!r} "
            "is not a readable value"
        ),
    )


def claims_from_prose(doc_id: str, revision: str, pages: Iterable[Page]) -> list[Claim]:
    """One claim per stated value found in the running text of each page."""

    claims: list[Claim] = []
    for page in pages:
        for line in printed_lines(page.words):
            equation = _STATION_EQUATION.fullmatch(line.text)
            if equation is not None:
                claims.append(_station_claim(doc_id, revision, page.number, line, equation))
            limits = _PROJECT_DESIGN_LIMITS.fullmatch(line.text)
            if limits is not None:
                claims.append(_alignment_span_claim(doc_id, revision, page.number, line, limits))
            for label in _LABELS:
                for match in pattern(label.pattern_id).regex.finditer(line.text):
                    if _introduces_value(match):
                        claims.append(_claim(doc_id, revision, page.number, line, match, label))
    return claims


def _station_claim(
    doc_id: str, revision: str, page: int, line: _Line, equation: re.Match[str]
) -> Claim:
    first, second = (read_chainage(equation[key]) for key in ("existing", "design"))
    readable = not isinstance(first, ParseProblem) and not isinstance(second, ParseProblem)
    anchor = line_anchor(doc_id, revision, page, line, equation)
    assert isinstance(anchor.location, PdfLocation)
    return Claim(
        id=_claim_id(doc_id, revision, page, anchor.location.bbox, equation.start(), STATION_EQUATION),
        entity_type=STATION_EQUATION,
        entity_key=document_local_key(doc_id, f"p{page}", repr(anchor.location.bbox)),
        attribute=STATION_EQUATION,
        literal=equation[0],
        chainage_m=None if isinstance(first, ParseProblem) else first.metres,
        value_decimal=None if isinstance(second, ParseProblem) else second.metres,
        unit="m",
        basis=Basis.UNKNOWN,
        anchor=anchor,
        empty_state=None if readable else EmptyState.UNREADABLE,
        reason=None if readable else "one or both station equation chainages are unreadable",
    )


def _alignment_span_claim(
    doc_id: str, revision: str, page: int, line: _Line, limits: re.Match[str]
) -> Claim:
    raw = limits["value"].rstrip(".")
    span = read_span(raw)
    length = None if isinstance(span, ParseProblem) else span.end_m - span.start_m
    if length is not None and length <= 0:
        length = None
    anchor = line_anchor(doc_id, revision, page, line, limits)
    assert isinstance(anchor.location, PdfLocation)
    return Claim(
        id=_claim_id(doc_id, revision, page, anchor.location.bbox, limits.start(), "chainage_span_m"),
        entity_type="project_limit",
        entity_key=raw if isinstance(span, ParseProblem) else f"{span.start_m.normalize()}:{span.end_m.normalize()}",
        attribute="chainage_span_m",
        literal=raw,
        value_decimal=length,
        unit="m",
        basis=Basis.DESIGN,
        anchor=anchor,
        empty_state=EmptyState.UNREADABLE if length is None else None,
        reason="project design chainage limits do not give a readable span" if length is None else None,
    )
