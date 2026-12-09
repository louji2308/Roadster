from __future__ import annotations

import pytest
from contracts.models import Verdict
from roadster.scribe import ScribeRejected, render
from roadster.skeptic.scribe_check import check_wording, offending_tokens

PAYLOAD = {
    "subject": "SYN-CH-001 width",
    "rule": "SYN-RULE-W",
    "doc_a": "SYN-DOC-A",
    "value_a": "10.00 m",
    "doc_b": "SYN-DOC-B",
    "value_b": "12.00 m",
    "provision": "not determined",
    "threshold": "not determined",
}


def test_text_built_only_from_the_payload_passes() -> None:
    text = "SYN-RULE-W, SYN-CH-001 width: SYN-DOC-A states 10.00 m; SYN-DOC-B states 12.00 m."
    assert check_wording(text, PAYLOAD) == text


def test_rendered_observation_passes() -> None:
    text = render(Verdict.CONFLICT, PAYLOAD)
    assert check_wording(text, PAYLOAD) == text


def test_number_outside_the_payload_is_rejected() -> None:
    with pytest.raises(ScribeRejected) as raised:
        check_wording("SYN-CH-001 width: 13.50 m", PAYLOAD)
    assert raised.value.tokens == ["13.50"]


def test_rule_id_outside_the_payload_is_rejected() -> None:
    with pytest.raises(ScribeRejected) as raised:
        check_wording("SYN-RULE-X applies to SYN-CH-001 width.", PAYLOAD)
    assert raised.value.tokens == ["SYN-RULE-X"]


def test_page_reference_outside_the_payload_is_rejected() -> None:
    assert offending_tokens("see SYN-DOC-A page 7", PAYLOAD) == ["7"]


def test_template_words_without_identifiers_pass() -> None:
    assert offending_tokens("The governing value is not decided here.", PAYLOAD) == []
