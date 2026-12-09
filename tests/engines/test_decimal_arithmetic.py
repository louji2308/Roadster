"""Recomputed totals are Decimal, rounded to 2 dp with ROUND_HALF_UP (AGENTS 2.2)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from contracts.models import Anchor, Basis, Claim, Mode, PdfLocation
from roadster.engines.arithmetic import _rows, _subtotals, q2


def _claim(claim_id: str, key: str, attribute: str, *, text=None, value=None) -> Claim:
    return Claim(
        id=claim_id,
        entity_type="boq",
        entity_key=key,
        attribute=attribute,
        literal=text if text is not None else str(value),
        value_text=text,
        value_decimal=None if value is None else Decimal(value),
        basis=Basis.EXISTING,
        anchor=Anchor(
            doc_id="SYN-DOC-A",
            revision="SYN-REV-1",
            location=PdfLocation(page=1, bbox=(0.0, 0.0, 10.0, 10.0)),
            extractor="ext-a",
            confidence=1.0,
        ),
    )


def _line(key: str, code: str, amount: str) -> list[Claim]:
    return [
        _claim(f"{key}-code", key, "boq_item_code", text=code),
        _claim(f"{key}-amount", key, "boq_amount", value=amount),
    ]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1.005", "1.01"),
        ("2.675", "2.68"),
        ("0.125", "0.13"),
        ("1.004", "1.00"),
        ("-1.005", "-1.01"),
        ("-3.10", "-3.10"),
        ("12.00", "12.00"),
    ],
)
def test_q2_rounds_half_up_and_keeps_exact_values(raw: str, expected: str) -> None:
    result = q2(Decimal(raw))
    assert isinstance(result, Decimal)
    assert str(result) == expected


def test_subtotal_check_uses_half_up_at_two_dp() -> None:
    components = [*_line("R1", "ITEM-1", "0.500"), *_line("R2", "ITEM-2", "0.505")]
    matching = [*components, *_line("R3", "SUB-TOTAL", "1.01")]
    assert _subtotals(_rows(tuple(matching)), Mode.REAL) == []


def test_subtotal_check_flags_a_real_difference_at_two_dp() -> None:
    components = [*_line("R1", "ITEM-1", "0.500"), *_line("R2", "ITEM-2", "0.505")]
    off = [*components, *_line("R3", "SUB-TOTAL", "1.00")]
    out = _subtotals(_rows(tuple(off)), Mode.REAL)
    assert len(out) == 1
    assert out[0].reason_code == "SUBTOTAL != SUM OF COMPONENTS (2 DP, ROUND_HALF_UP)"
