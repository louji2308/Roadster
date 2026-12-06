"""Read decimal quantities from table cells without ever touching ``float``.

A quantity is copied from the source token, so the reader accepts only shapes whose
meaning is unambiguous: an optional sign, thousands grouping in a recognised style, one
decimal point, and an optional currency/percent/unit decoration. Everything else
returns a :class:`~roadster.ledger.chainage.ParseProblem` so the caller records an
``UNREADABLE`` claim instead of inventing a number (AGENTS §2.2).
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from roadster.ledger.chainage import AMBIGUOUS, MALFORMED, ParseProblem
from roadster.match.normalise import is_unit_token

# ``Rs. 1,234.50`` / ``₹1234`` — decoration that carries no numeric meaning.
_CURRENCY = re.compile(r"^(?:rs\.?|inr|rupees?|₹)\s*", re.IGNORECASE)
# ``(1,234.50)`` is how an Indian BOQ writes a negative.
_PARENTHESES = re.compile(r"^\((.*)\)$")
# Western ``1,234,567`` and Indian ``12,34,567`` grouping, both unambiguous.
_GROUPED = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?$")
_PLAIN = re.compile(r"^(?:\d+(?:\.\d+)?|\.\d+)$")
_SIGNS = ("-", "\u2212", "\u2013", "\u2014")


def _strip_suffixes(text: str) -> str:
    """Drop a trailing percent sign or unit token (``340 cum`` → ``340``)."""

    text = text.strip().rstrip(".,;:")
    if text.endswith("%"):
        return text[:-1].strip()
    parts = text.split()
    if len(parts) > 1 and is_unit_token(parts[-1]):
        return " ".join(parts[:-1]).strip()
    return text


def read_decimal(raw: str) -> Decimal | ParseProblem:
    """Read one quantity, or explain why it cannot be read."""

    if not isinstance(raw, str):
        return ParseProblem(MALFORMED, str(raw), "not text")
    text = raw.replace("\u00a0", " ").strip()
    if not text:
        return ParseProblem(MALFORMED, raw, "empty")

    negative = False
    wrapped = _PARENTHESES.match(text)
    if wrapped:
        negative = True
        text = wrapped.group(1).strip()

    text = _CURRENCY.sub("", text)
    text = _strip_suffixes(text)
    if text[:1] in _SIGNS:
        negative = True
        text = text[1:].strip()

    if "," in text:
        if not _GROUPED.match(text):
            return ParseProblem(AMBIGUOUS, raw, "thousands/decimal separator is ambiguous")
        text = text.replace(",", "")
    if not _PLAIN.match(text):
        return ParseProblem(MALFORMED, raw, "not a plain decimal")
    try:
        value = Decimal(text)
    except InvalidOperation:  # pragma: no cover - guarded by _PLAIN
        return ParseProblem(MALFORMED, raw, "not a decimal")
    return -value if negative else value
