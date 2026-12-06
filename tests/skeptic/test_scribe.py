from __future__ import annotations

from decimal import Decimal

import pytest
from contracts.models import Verdict
from hypothesis import assume, given
from hypothesis import strategies as st
from roadster.scribe import (
    ScribeError,
    ScribeRejected,
    load_templates,
    payload_tokens,
    render,
    value_tokens,
    verify,
)

PAYLOAD = {
    "subject": "SYN-CH-001 width",
    "doc_a": "SYN-DOC-A",
    "value_a": "10.00 m",
    "doc_b": "SYN-DOC-B",
    "value_b": "12.00 m",
    "provision": "not determined",
    "threshold": "not determined",
}


def test_every_verdict_has_a_template_with_matching_slots() -> None:
    templates = load_templates()
    assert set(templates) == {v.value for v in Verdict}
    for template in templates.values():
        assert template.descriptive_only is True


def test_render_fills_only_from_payload() -> None:
    text = render(Verdict.CONFLICT, PAYLOAD)
    assert "10.00 m" in text and "12.00 m" in text
    assert verify(text, PAYLOAD) == []


def test_render_rejects_missing_slot() -> None:
    partial = {k: v for k, v in PAYLOAD.items() if k != "value_b"}
    with pytest.raises(ScribeError):
        render(Verdict.CONFLICT, partial)


def test_verifier_rejects_out_of_payload_number() -> None:
    assert verify("SYN-CH-001 width: 13.50 m", PAYLOAD) == ["13.50"]


def test_verifier_rejects_number_not_in_payload_even_when_close() -> None:
    assert verify("states 12.5 m", PAYLOAD) == ["12.5"]


def test_verifier_ignores_template_words_without_digits() -> None:
    assert verify("states the governing value is not decided here", PAYLOAD) == []


def test_rejection_carries_offending_tokens() -> None:
    assert ScribeRejected(["13.50"]).tokens == ["13.50"]


_amounts = st.decimals(min_value=0, max_value=9999, places=2, allow_nan=False, allow_infinity=False)


@given(a=_amounts, b=_amounts)
def test_scribe_output_tokens_are_subset_of_payload(a: Decimal, b: Decimal) -> None:
    payload = dict(PAYLOAD, value_a=f"{a} m", value_b=f"{b} m")
    text = render(Verdict.CONFLICT, payload)
    assert value_tokens(text) <= payload_tokens(payload)


@given(a=_amounts, stray=_amounts)
def test_injected_number_is_rejected(a: Decimal, stray: Decimal) -> None:
    payload = dict(PAYLOAD, value_a=f"{a} m")
    assume(str(stray) not in payload_tokens(payload))
    text = render(Verdict.CONFLICT, payload) + f" Extra {stray}."
    assert str(stray) in verify(text, payload)
