"""BOQ checks per workbook: duplicate items, unit mismatch, quantity vs length x width.

Rows are keyed by (document, entity_key). Total rows (SUB-TOTAL, CARRIED-FWD) are never
treated as items. Emits Candidates only.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from decimal import ROUND_HALF_UP, Decimal

from contracts.models import Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

FAMILY = "boq"
RULE_DUPLICATE = "BOQ-DUPLICATE"
RULE_UNIT = "BOQ-UNIT"
RULE_AREA = "BOQ-QTY-AREA"

_TWO_DP = Decimal("0.01")
_TOTAL_CODES = frozenset({"SUB-TOTAL", "CARRIED-FWD"})


def _candidate(rule_id: str, claims: list[Claim], reason: str, mode: Mode) -> Candidate:
    return Candidate(
        rule_id=rule_id,
        family=FAMILY,
        claim_ids=[claim.id for claim in claims],
        reason_code=reason,
        mode=mode,
    )


def _items(claims: tuple[Claim, ...]) -> dict[tuple[str, str], dict[str, Claim]]:
    rows: dict[tuple[str, str], dict[str, Claim]] = defaultdict(dict)
    for claim in claims:
        if claim.attribute.startswith("boq_"):
            rows[(claim.anchor.doc_id, claim.entity_key)][claim.attribute] = claim
    return {
        key: row
        for key, row in rows.items()
        if "boq_item_code" in row and row["boq_item_code"].value_text not in _TOTAL_CODES
    }


def _duplicates(items: dict[tuple[str, str], dict[str, Claim]], mode: Mode) -> list[Candidate]:
    groups: dict[tuple[str, str], list[tuple[str, dict[str, Claim]]]] = defaultdict(list)
    for (doc_id, key), row in sorted(items.items()):
        code = row["boq_item_code"].value_text
        groups[(doc_id, code or "")].append((key, row))

    out: list[Candidate] = []
    for (_doc, _code), members in sorted(groups.items()):
        for (_ka, a), (_kb, b) in _pairs(members):
            quantity_a, quantity_b = _dec(a, "boq_quantity"), _dec(b, "boq_quantity")
            rate_a, rate_b = _dec(a, "boq_rate"), _dec(b, "boq_rate")
            if None in (quantity_a, quantity_b, rate_a, rate_b):
                continue
            if (
                _text(a, "boq_unit") == _text(b, "boq_unit")
                and quantity_a == quantity_b
                and rate_a == rate_b
            ):
                out.append(
                    _candidate(
                        RULE_DUPLICATE,
                        [a["boq_item_code"], b["boq_item_code"]],
                        "ITEM BILLED TWICE WITH SAME QUANTITY AND RATE",
                        mode,
                    )
                )
    return out


def _units(items: dict[tuple[str, str], dict[str, Claim]], mode: Mode) -> list[Candidate]:
    groups: dict[tuple[str, str], list[tuple[str, dict[str, Claim]]]] = defaultdict(list)
    for (doc_id, key), row in sorted(items.items()):
        code = row["boq_item_code"].value_text
        groups[(doc_id, code or "")].append((key, row))

    out: list[Candidate] = []
    for members in groups.values():
        for (_ka, a), (_kb, b) in _pairs(members):
            unit_a = _text(a, "boq_unit")
            unit_b = _text(b, "boq_unit")
            if unit_a and unit_b and unit_a != unit_b:
                out.append(
                    _candidate(
                        RULE_UNIT,
                        [a["boq_unit"], b["boq_unit"]],
                        "SAME ITEM CODE BILLED IN DIFFERENT UNITS",
                        mode,
                    )
                )
    return out


def _area(items: dict[tuple[str, str], dict[str, Claim]], mode: Mode) -> list[Candidate]:
    out: list[Candidate] = []
    for row in items.values():
        length = _dec(row, "boq_length")
        width = _dec(row, "boq_width")
        quantity = _dec(row, "boq_quantity")
        unit = _text(row, "boq_unit")
        if None in (length, width, quantity) or unit != "SQM":
            continue
        assert length is not None and width is not None and quantity is not None
        expected = (length * width).quantize(_TWO_DP, rounding=ROUND_HALF_UP)
        if expected != quantity.quantize(_TWO_DP, rounding=ROUND_HALF_UP):
            out.append(
                _candidate(
                    RULE_AREA,
                    [row["boq_quantity"], row["boq_length"], row["boq_width"]],
                    "QUANTITY != LENGTH x WIDTH",
                    mode,
                )
            )
    return out


_Row = tuple[str, dict[str, Claim]]


def _pairs(members: list[_Row]) -> Iterator[tuple[_Row, _Row]]:
    for index, first in enumerate(members):
        for second in members[index + 1 :]:
            if first[0] != second[0]:
                yield first, second


def _dec(row: dict[str, Claim], attribute: str) -> Decimal | None:
    claim = row.get(attribute)
    return claim.value_decimal if claim is not None else None


def _text(row: dict[str, Claim], attribute: str) -> str | None:
    claim = row.get(attribute)
    if claim is None or not claim.value_text:
        return None
    return claim.value_text.strip()


def _mode(ctx: RunContext) -> Mode:
    # RunContext carries no mode yet; default to SYNTHETIC so an unlabelled run is never shown as real.
    return getattr(ctx, "mode", Mode.SYNTHETIC)


@register_engine("boq", (FAMILY,))
class Boq:
    def run(self, ctx: RunContext) -> list[Candidate]:
        mode = _mode(ctx)
        items = _items(tuple(ctx.claims))
        return [*_duplicates(items, mode), *_units(items, mode), *_area(items, mode)]


engine = Boq()
