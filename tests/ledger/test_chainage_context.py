"""Bare chainage forms read as metres only when the column header names a chainage (P2-30).

``12.480``, ``Km 12/480`` and ``12/480`` carry no unit, so the header is the only evidence.
Without a chainage header they keep abstaining as MALFORMED (see test_chainage_forms.py).
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from contracts.models import EmptyState
from roadster.ledger.chainage import (
    MALFORMED,
    Chainage,
    ParseProblem,
    read_chainage,
    read_chainage_in_context,
)
from roadster.ledger.claims import TableContext, rows_to_claims


@pytest.mark.parametrize("raw", ["12.480", "Km 12.480", "Km 12/480", "12/480"])
def test_bare_forms_read_to_metres_under_chainage_header(raw: str) -> None:
    result = read_chainage_in_context(raw, header_is_chainage=True)
    assert isinstance(result, Chainage)
    assert result.metres == Decimal("12480")
    assert isinstance(result.metres, Decimal)


@pytest.mark.parametrize("raw", ["12.480", "Km 12/480", "12/480"])
def test_bare_forms_abstain_without_chainage_header(raw: str) -> None:
    result = read_chainage_in_context(raw, header_is_chainage=False)
    assert isinstance(result, ParseProblem)
    assert result.reason == MALFORMED


def test_full_form_reads_without_chainage_header() -> None:
    result = read_chainage_in_context("12+480", header_is_chainage=False)
    assert isinstance(result, Chainage)
    assert result.metres == Decimal("12480")


@pytest.mark.parametrize("raw", ["12+480", "12.480 km", "12480 m", "Km 12+480"])
def test_other_forms_unchanged_under_chainage_header(raw: str) -> None:
    assert read_chainage_in_context(raw, header_is_chainage=True) == read_chainage(raw)


def test_bare_form_with_extra_digits_abstains_under_chainage_header() -> None:
    result = read_chainage_in_context("12/4800", header_is_chainage=True)
    assert isinstance(result, ParseProblem)
    assert result.reason == MALFORMED


def test_table_builder_reads_bare_chainage_only_in_chainage_column() -> None:
    context = TableContext(doc_id="doc", revision="r1", extractor="test")
    batch = rows_to_claims(
        [["Chainage", "Quantity"], ["Km 12/480", "12/480"]],
        context,
    )
    by_attribute = batch.by_attribute()
    chainage = by_attribute["chainage"][0]
    quantity = by_attribute["quantity"][0]
    assert chainage.chainage_m == Decimal("12480")
    assert chainage.empty_state is None
    assert quantity.empty_state is EmptyState.UNREADABLE
