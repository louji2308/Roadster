"""Clause 1.3 arithmetic: Decimal recompute at 2 dp, ROUND_HALF_UP, numerals vs words.

Quantities are never float. Every comparison rounds both sides to 2 dp with ROUND_HALF_UP
first, so a difference that vanishes at 2 dp is not a finding. Emits Candidates only.
"""

from __future__ import annotations

import re
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.engines.chainage_checks import project_limits

RULE_LINE = "ARITH-TOTAL"
RULE_SUBTOTAL = "ARITH-TOTAL"
RULE_WORDS = "NUM-WORDS"
RULE_DERIVED = "DERIVATION"
RULE_EQUAL_2DP = "ARITH-TOTAL"

_TWO_DP = Decimal("0.01")
_TOTAL_CODES = frozenset({"SUB-TOTAL", "CARRIED-FWD"})
_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}  # fmt: skip
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}  # fmt: skip
_SCALES = {
    "thousand": 1_000, "lakh": 100_000, "lakhs": 100_000,
    "crore": 10_000_000, "crores": 10_000_000,
}  # fmt: skip
_IGNORED = frozenset({"rupees", "rupee", "rs", "only", "and"})


def q2(value: Decimal) -> Decimal:
    return value.quantize(_TWO_DP, rounding=ROUND_HALF_UP)


def words_to_amount(text: str) -> Decimal | None:
    """Read an Indian-system amount in words; None (abstain) on any unknown token."""

    total = 0
    current = 0
    seen = False
    for token in re.findall(r"[a-z]+", text.lower()):
        if token in _IGNORED:
            continue
        if token in _UNITS:
            current += _UNITS[token]
        elif token in _TENS:
            current += _TENS[token]
        elif token == "hundred":
            current = (current or 1) * 100
        elif token in _SCALES:
            total += (current or 1) * _SCALES[token]
            current = 0
        else:
            return None
        seen = True
    if not seen:
        return None
    return Decimal(total + current)


def _candidate(rule_id: str, claims: list[Claim], reason: str, mode: Mode) -> Candidate:
    return Candidate(
        rule_id=rule_id,
        family=rule_id,
        claim_ids=[claim.id for claim in claims],
        reason_code=reason,
        mode=mode,
    )


def _rows(claims: tuple[Claim, ...]) -> dict[tuple[str, str], dict[str, Claim]]:
    rows: dict[tuple[str, str], dict[str, Claim]] = defaultdict(dict)
    for claim in claims:
        rows[(claim.anchor.doc_id, claim.entity_key)][claim.attribute] = claim
    return rows


def _line_amounts(rows: dict[tuple[str, str], dict[str, Claim]], mode: Mode) -> list[Candidate]:
    out: list[Candidate] = []
    for key in sorted(rows):
        row = rows[key]
        code = row.get("boq_item_code")
        if code is not None and code.value_text in _TOTAL_CODES:
            continue
        needed = [row.get("boq_quantity"), row.get("boq_rate"), row.get("boq_amount")]
        if any(claim is None or claim.value_decimal is None for claim in needed):
            continue
        quantity, rate, amount = needed  # type: ignore[misc]
        assert quantity and rate and amount
        expected = q2(quantity.value_decimal * rate.value_decimal)  # type: ignore[operator]
        if expected != q2(amount.value_decimal):  # type: ignore[arg-type]
            out.append(
                _candidate(
                    RULE_LINE,
                    [amount, quantity, rate],
                    "AMOUNT != QUANTITY x RATE (2 DP, ROUND_HALF_UP)",
                    mode,
                )
            )
    return out


def _subtotals(rows: dict[tuple[str, str], dict[str, Claim]], mode: Mode) -> list[Candidate]:
    by_doc: dict[str, list[dict[str, Claim]]] = defaultdict(list)
    for (doc_id, _key), row in sorted(rows.items()):
        if "boq_item_code" in row:
            by_doc[doc_id].append(row)

    out: list[Candidate] = []
    for doc_id in sorted(by_doc):
        table = by_doc[doc_id]
        subtotal_rows = [r for r in table if r["boq_item_code"].value_text == "SUB-TOTAL"]
        components = [r for r in table if r["boq_item_code"].value_text not in _TOTAL_CODES]
        if len(subtotal_rows) != 1 or not components:
            continue
        subtotal = subtotal_rows[0].get("boq_amount")
        if subtotal is None or subtotal.value_decimal is None:
            continue
        amounts = [r.get("boq_amount") for r in components]
        if any(a is None or a.value_decimal is None for a in amounts):
            # Abstain: an unreadable component makes the subtotal check unsound.
            continue
        total = sum(
            (a.value_decimal for a in amounts if a and a.value_decimal is not None), Decimal(0)
        )
        if q2(total) != q2(subtotal.value_decimal):
            members = [a for a in amounts if a is not None]
            out.append(
                _candidate(
                    RULE_SUBTOTAL,
                    [subtotal, *members],
                    "SUBTOTAL != SUM OF COMPONENTS (2 DP, ROUND_HALF_UP)",
                    mode,
                )
            )
    return out


def _words_vs_figures(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    words = {c.entity_key: c for c in claims if c.attribute == "cost_in_words" and c.value_text}
    figures = {
        c.entity_key: c
        for c in claims
        if c.attribute == "cost_in_figures" and c.value_decimal is not None
    }
    out: list[Candidate] = []
    for key in sorted(words.keys() & figures.keys()):
        amount = words_to_amount(words[key].value_text or "")
        figure = figures[key].value_decimal
        if amount is None or figure is None:
            continue
        if q2(amount) != q2(figure):
            out.append(_candidate(RULE_WORDS, [words[key], figures[key]], "WORDS != FIGURES", mode))
    return out


def _derived_length(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    limits = project_limits(claims)
    if limits is None:
        return []
    span, limit_claim = limits
    out: list[Candidate] = []
    for claim in claims:
        if claim.attribute != "project_length_km" or claim.value_decimal is None:
            continue
        expected_km = (span.end_m - span.start_m) / Decimal(1000)
        if q2(expected_km) != q2(claim.value_decimal):
            out.append(
                _candidate(
                    RULE_DERIVED,
                    [claim, limit_claim],
                    "LENGTH != LIMITS DIFFERENCE (2 DP, ROUND_HALF_UP)",
                    mode,
                )
            )
    return out


def _equal_2dp(rows: dict[tuple[str, str], dict[str, Claim]], mode: Mode) -> list[Candidate]:
    out: list[Candidate] = []
    for key in sorted(rows):
        row = rows[key]
        left = row.get("curve_length_m")
        right = row.get("design_length_m")
        if (
            left is None
            or right is None
            or left.value_decimal is None
            or right.value_decimal is None
        ):
            continue
        if q2(left.value_decimal) != q2(right.value_decimal):
            out.append(_candidate(RULE_EQUAL_2DP, [left, right], "LENGTHS DIFFER AT 2 DP", mode))
    return out


def _mode(ctx: RunContext) -> Mode:
    return ctx.mode


@register_engine("arithmetic", (RULE_LINE, RULE_WORDS, RULE_DERIVED))
class Arithmetic:
    def run(self, ctx: RunContext) -> list[Candidate]:
        mode = _mode(ctx)
        claims = tuple(ctx.claims)
        rows = _rows(claims)
        return [
            *_line_amounts(rows, mode),
            *_subtotals(rows, mode),
            *_words_vs_figures(claims, mode),
            *_derived_length(claims, mode),
            *_equal_2dp(rows, mode),
        ]


engine = Arithmetic()
