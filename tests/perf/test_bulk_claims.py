"""P11-06: claims are written in batches and the ledger holds the same rows."""

from __future__ import annotations

from contracts.models import Anchor, Basis, Claim, PdfLocation
from roadster.ledger.repository import CLAIM_BATCH, Repository


def _claim(identifier: str, literal: str) -> Claim:
    return Claim(
        id=identifier,
        entity_type="table_row",
        entity_key="k",
        attribute="a",
        literal=literal,
        value_text=literal,
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id="d", revision="1", location=PdfLocation(page=1, bbox=(0, 0, 1, 1)),
            extractor="x", confidence=1.0,
        ),
    )


def test_more_claims_than_one_batch_are_all_written() -> None:
    total = CLAIM_BATCH * 2 + 37
    claims = [_claim(f"{n:064x}", str(n)) for n in range(total)]
    with Repository.open(":memory:") as repository:
        assert repository.add_claims(claims) == total
        stored = repository.snapshot().claims
        assert len(stored) == total
        assert {c.id: c.literal for c in stored} == {c.id: c.literal for c in claims}


def test_a_repeated_id_keeps_the_last_values_across_calls_and_in_one_batch() -> None:
    with Repository.open(":memory:") as repository:
        repository.add_claims([_claim("1" * 64, "first"), _claim("1" * 64, "second")])
        assert [c.literal for c in repository.snapshot().claims] == ["second"]
        repository.add_claims([_claim("1" * 64, "third")])
        assert [c.literal for c in repository.snapshot().claims] == ["third"]
