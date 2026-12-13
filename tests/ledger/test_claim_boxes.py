"""A table claim is anchored to the box of the cell it was read from, so its evidence can be drawn."""

from __future__ import annotations

from contracts.models import PdfLocation
from roadster.ledger.claims import Table, TableCell, TableContext, table_to_claims

CONTEXT = TableContext(doc_id="doc-a", revision="r1", extractor="test")


def _table() -> Table:
    rows = [["Structure Code", "Span (m)"], ["BR-02", "12"], ["BR-03", "18"]]
    cells = tuple(
        TableCell(
            row=r,
            column=c,
            text=text,
            bbox=(10.0 + 100.0 * c, 20.0 + 30.0 * r, 90.0 + 100.0 * c, 40.0 + 30.0 * r),
        )
        for r, row in enumerate(rows)
        for c, text in enumerate(row)
    )
    return Table(cells=cells, page=1)


def test_each_claim_keeps_the_box_of_its_own_cell() -> None:
    batch = table_to_claims(_table(), CONTEXT)
    spans = [claim for claim in batch.claims if claim.attribute == "span_m"]
    assert len(spans) == 2
    boxes = []
    for claim in spans:
        assert isinstance(claim.anchor.location, PdfLocation)
        boxes.append(tuple(claim.anchor.location.bbox))
    assert boxes == [(110.0, 50.0, 190.0, 70.0), (110.0, 80.0, 190.0, 100.0)]
