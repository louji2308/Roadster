"""Build C1 claims from one table: header row → canonical fields, cells → claims.

Only table cells become claims (plan P1 re-plan, decision 3: raw words stay inside the
extractor). Each claim is anchored to its page/cell, keeps the literal token and the
exact ``Decimal`` value, and carries an explicit ``EmptyState`` when the cell is blank
or unreadable. A column that does not resolve to a canonical field is never guessed: it
is returned as an ``UnmappedHeader`` for the officer to map.

Claim ids are a content hash of ``doc/revision/page/table/row/column``, so re-running
extraction on the same document yields the same ids (AGENTS §10 determinism). Entity keys
follow :mod:`roadster.ledger.keys`: a structure code or chainage is shared across documents,
and a row without one is document-local.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256

from contracts.models import (
    Anchor,
    Basis,
    Claim,
    EmptyState,
    PdfLocation,
    SheetLocation,
    UnmappedHeader,
)

from roadster.ledger.chainage import ParseProblem, read_chainage_in_context, read_span
from roadster.ledger.empty import classify_empty, is_blank
from roadster.ledger.keys import document_local_key, shared_key
from roadster.ledger.numbers import read_decimal
from roadster.match.canonical import CanonicalVocabulary, HeaderMatch, load_vocabulary
from roadster.match.headers import map_headers
from roadster.match.patterns import pattern

DECIMAL_KINDS = frozenset({"decimal", "integer"})
CHAINAGE_KINDS = frozenset({"chainage"})
SPAN_KINDS = frozenset({"span"})

ROW_ENTITY = "table_row"


@dataclass(frozen=True, slots=True)
class TableCell:
    """One cell of a table: zero-based row/column plus the literal text as read."""

    row: int
    column: int
    text: str
    bbox: tuple[float, float, float, float] | None = None


@dataclass(frozen=True, slots=True)
class Table:
    """A rectangular table of cells, from a PDF page or a workbook sheet."""

    cells: tuple[TableCell, ...]
    page: int = 1
    index: int = 0
    sheet: str | None = None
    inferred: bool = False

    @classmethod
    def from_rows(
        cls,
        rows: Sequence[Sequence[str]],
        *,
        page: int = 1,
        index: int = 0,
        sheet: str | None = None,
    ) -> Table:
        """Build a bbox-less table from plain text rows (the shape tests build in code)."""

        cells = tuple(
            TableCell(row=row_index, column=column, text=str(value))
            for row_index, row in enumerate(rows)
            for column, value in enumerate(row)
        )
        return cls(cells=cells, page=page, index=index, sheet=sheet)

    def by_row(self) -> dict[int, dict[int, str]]:
        rows: dict[int, dict[int, str]] = {}
        for cell in self.cells:
            rows.setdefault(cell.row, {})[cell.column] = cell.text
        return rows

    def width(self) -> int:
        return max((cell.column for cell in self.cells), default=-1) + 1


@dataclass(frozen=True, slots=True)
class TableContext:
    """Where the table came from: enough to anchor every claim it produces."""

    doc_id: str
    revision: str
    extractor: str
    basis: Basis = Basis.UNKNOWN
    confidence: float = 0.0
    entity_type: str = ROW_ENTITY


@dataclass(frozen=True, slots=True)
class ClaimBatch:
    """Claims built from one table, plus what stayed unmapped or was skipped."""

    claims: tuple[Claim, ...] = ()
    unmapped: tuple[UnmappedHeader, ...] = ()
    header_row: int | None = None
    skipped_rows: tuple[int, ...] = ()

    def by_attribute(self) -> dict[str, tuple[Claim, ...]]:
        grouped: dict[str, list[Claim]] = {}
        for claim in self.claims:
            grouped.setdefault(claim.attribute, []).append(claim)
        return {name: tuple(items) for name, items in grouped.items()}

    def of_state(self, state: EmptyState) -> tuple[Claim, ...]:
        return tuple(claim for claim in self.claims if claim.empty_state is state)


def column_letters(column: int) -> str:
    """Zero-based column index → spreadsheet letters (``0`` → ``A``, ``26`` → ``AA``)."""

    if column < 0:
        raise ValueError("column must be >= 0")
    letters = ""
    remaining = column + 1
    while remaining:
        remaining, remainder = divmod(remaining - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters


def cell_reference(row: int, column: int) -> str:
    """Zero-based row/column → A1 notation (row 0 is spreadsheet row 1)."""

    return f"{column_letters(column)}{row + 1}"


def claim_id(doc_id: str, revision: str, page: int, table_index: int, row: int, column: int) -> str:
    """Stable content hash for one cell of one document revision."""

    key = f"{doc_id}\0{revision}\0{page}\0{table_index}\0{row}\0{column}"
    return sha256(key.encode("utf-8")).hexdigest()


def _anchor(table: Table, cell: TableCell, context: TableContext) -> Anchor:
    if table.sheet is not None:
        location: PdfLocation | SheetLocation = SheetLocation(
            sheet=table.sheet, cell=cell_reference(cell.row, cell.column)
        )
    else:
        location = PdfLocation(page=max(table.page, 1), bbox=cell.bbox or (0.0, 0.0, 0.0, 0.0))
    return Anchor(
        doc_id=context.doc_id,
        revision=context.revision,
        location=location,
        extractor=context.extractor,
        confidence=context.confidence,
    )


MARKER_REASON = "the cell holds an unreadable marker"

_Value = tuple[Decimal | None, str | None, Decimal | None, EmptyState | None, str | None]


def _unreadable(problem: ParseProblem) -> _Value:
    """The reason code and what the parser saw, as text an officer can read."""

    reason = f"{problem.reason}: {problem.detail}" if problem.detail else problem.reason
    return None, None, None, EmptyState.UNREADABLE, reason


def _value_for(raw: str, match: HeaderMatch) -> _Value:
    """Return (value_decimal, value_text, chainage_m, empty_state, reason) for one cell."""

    state = classify_empty(raw)
    if state is not None:
        reason = MARKER_REASON if state is EmptyState.UNREADABLE else None
        return None, None, None, state, reason
    if is_blank(raw):
        return None, None, None, EmptyState.MISSING, None

    kind = match.field.kind
    if kind in DECIMAL_KINDS:
        read = read_decimal(raw)
        if isinstance(read, ParseProblem):
            return _unreadable(read)
        return read, None, None, None, None
    if kind in CHAINAGE_KINDS:
        chainage = read_chainage_in_context(raw, header_is_chainage=True)
        if isinstance(chainage, ParseProblem):
            return _unreadable(chainage)
        return None, str(chainage), chainage.metres, None, None
    if kind in SPAN_KINDS:
        span = read_span(raw)
        if isinstance(span, ParseProblem):
            return _unreadable(span)
        return None, str(span), None, None, None
    return None, raw, None, None, None


def _row_code(cells: dict[int, str]) -> str | None:
    for column in sorted(cells):
        match = pattern("structure_code_prefix").test(cells[column])
        if match is not None:
            return match.group(1)
    return None


def _row_chainage(cells: dict[int, str], matches: dict[int, HeaderMatch]) -> Decimal | None:
    for column, match in sorted(matches.items()):
        if match.field.kind in CHAINAGE_KINDS:
            chainage_m = _value_for(cells.get(column, ""), match)[2]
            if chainage_m is not None:
                return chainage_m
    return None


def _entity_keys(
    table: Table,
    context: TableContext,
    data_rows: dict[int, dict[int, str]],
    matches: dict[int, HeaderMatch],
) -> dict[int, str]:
    """One entity key per data row, following the rule in :mod:`roadster.ledger.keys`.

    A shared key (code, then chainage) that repeats within this table is a guess, so those rows
    take the document-local key instead.
    """

    shared = {
        row_index: shared_key(code=_row_code(cells), chainage_m=_row_chainage(cells, matches))
        for row_index, cells in data_rows.items()
    }
    repeats = Counter(key for key in shared.values() if key is not None)
    return {
        row_index: (
            key
            if key is not None and repeats[key] == 1
            else document_local_key(
                context.doc_id, f"p{table.page}", f"t{table.index}", f"r{row_index}"
            )
        )
        for row_index, key in shared.items()
    }


def _header_rows(rows: dict[int, dict[int, str]], first: int) -> list[int]:
    """The header is the first row, and a second row when it carries words only and a later row has figures.

    A table of words only keeps a one-row header, so no data row is taken as a header.
    """

    ordered = sorted(rows)
    header = [first]  # a sub-header is a unit row; any other second row is data
    if len(ordered) >= 3 and ordered[0] == first:
        second = ordered[1]
        second_text = [text.strip() for text in rows[second].values() if text.strip()]
        later_figures = any(_has_figure(text) for index in ordered[2:] for text in rows[index].values())
        if second_text and all(_is_unit(text) for text in second_text) and later_figures:
            header.append(second)
    return header


def _has_figure(text: str) -> bool:
    return bool(re.search(r"\d", text))


_UNIT_TOKEN = re.compile(r"\(?[A-Za-z%\u00b2\u00b3/]{1,6}\)?")


def _is_unit(text: str) -> bool:
    """A unit label such as (km), (m) or sq.m: one short token, no spaces, no figures."""
    return bool(_UNIT_TOKEN.fullmatch(text)) and not _has_figure(text)


def table_to_claims(
    table: Table,
    context: TableContext,
    vocabulary: CanonicalVocabulary | None = None,
) -> ClaimBatch:
    """Turn a table into claims: the first non-empty row is the header row."""

    rows = table.by_row()
    if not rows:
        return ClaimBatch()
    if table.width() <= 0:
        return ClaimBatch()

    header_row = min(rows)
    width = table.width()
    header_rows = _header_rows(rows, header_row)
    headers = [
        " ".join(
            text
            for text in (rows[index].get(column, "").strip() for index in header_rows)
            if text
        )
        for column in range(width)
    ]
    mapping = map_headers(headers, vocabulary or load_vocabulary())

    unmapped_counts = Counter(mapping.unmapped)
    unmapped = tuple(
        UnmappedHeader(doc_id=context.doc_id, observed_header=header, occurrences=count)
        for header, count in sorted(unmapped_counts.items())
    )

    claims: list[Claim] = []
    skipped: list[int] = []
    data_rows: dict[int, dict[int, str]] = {}
    for row_index in sorted(index for index in rows if index > header_rows[-1]):
        cells = rows[row_index]
        if all(is_blank(text) for text in cells.values()):
            skipped.append(row_index)
            continue
        data_rows[row_index] = cells
    entity_keys = _entity_keys(table, context, data_rows, mapping.matches)
    # A claim keeps the box of the cell it was read from; without this its anchor has no region to draw.
    source_cells = {(item.row, item.column): item for item in table.cells}
    for row_index, cells in data_rows.items():
        entity_key = entity_keys[row_index]
        for column, match in sorted(mapping.matches.items()):
            raw = cells.get(column, "")
            cell = source_cells.get((row_index, column)) or TableCell(
                row=row_index, column=column, text=raw
            )
            value_decimal, value_text, chainage_m, state, reason = _value_for(raw, match)
            claims.append(
                Claim(
                    id=claim_id(
                        context.doc_id, context.revision, table.page, table.index, row_index, column
                    ),
                    entity_type=context.entity_type,
                    entity_key=entity_key,
                    attribute=match.field.name,
                    literal=raw,
                    value_decimal=value_decimal,
                    value_text=value_text,
                    unit=match.unit,
                    chainage_m=chainage_m,
                    basis=context.basis,
                    anchor=_anchor(table, cell, context),
                    empty_state=state,
                    reason=reason,
                )
            )
    return ClaimBatch(
        claims=tuple(claims),
        unmapped=unmapped,
        header_row=header_row,
        skipped_rows=tuple(skipped),
    )


def rows_to_claims(
    rows: Sequence[Sequence[str]],
    context: TableContext,
    *,
    page: int = 1,
    index: int = 0,
    sheet: str | None = None,
    vocabulary: CanonicalVocabulary | None = None,
) -> ClaimBatch:
    """Convenience wrapper for plain text rows (tests build their inputs this way)."""

    return table_to_claims(
        Table.from_rows(rows, page=page, index=index, sheet=sheet),
        context,
        vocabulary=vocabulary,
    )


def unmapped_headers(batches: Iterable[ClaimBatch]) -> tuple[UnmappedHeader, ...]:
    """Merge unmapped headers across tables, summing occurrences per (doc, header)."""

    totals: Counter[tuple[str, str]] = Counter()
    for batch in batches:
        for item in batch.unmapped:
            totals[(item.doc_id, item.observed_header)] += item.occurrences
    return tuple(
        UnmappedHeader(doc_id=doc_id, observed_header=header, occurrences=count)
        for (doc_id, header), count in sorted(totals.items())
    )
