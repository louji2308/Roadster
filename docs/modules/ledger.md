# Module: roadster/ledger

## Purpose

The ledger turns extracted table cells into C1 claims. Each claim keeps its literal token, its exact Decimal value where one exists, its anchor (document, page, table, row, column) and an explicit empty state when a cell is blank or unreadable. The ledger also holds the SQLite store the API reads from.

## Main entry points

- `table_to_claims`, `rows_to_claims`, `unmapped_headers`, `ClaimBatch`, `Table`, `TableCell`, `TableContext` (`claims.py`).
- `parse_chainage`, `read_chainage`, `read_chainage_in_context`, `read_span`, `format_chainage`, `within_tolerance`, `Chainage`, `Span`, `ParseProblem`, `ChainageError` (`chainage.py`).
- `read_decimal` (`numbers.py`): quantities read without `float`.
- `classify_empty`, `empty_state_or_blank`, `is_blank` (`empty.py`): blank, nil, missing or unreadable.
- `shared_key`, `document_local_key`, `is_document_local` (`keys.py`): entity keys shared across documents.
- `table_confidence` (`confidence.py`): anchor confidence from how the text was read.
- `Repository` and `LedgerSnapshot` (`repository.py`): the only module that talks to SQLite (SQLAlchemy 2, SQLite dialect, WAL).
- `create_db_engine`, `create_schema` and twelve ORM row classes (`db.py`).

## Inputs

Extracted tables and cells from `roadster/extract`, with the canonical header mapping from `roadster/match`.

## Outputs

Claims, unmapped headers and empty states, and the persisted tables read by the API and the engines.

## Rules and limits

- Chainage is never a float. `Km 12+340` is read as exact metres.
- A bare value with no chainage pattern raises MALFORMED. A separator that cannot be read safely raises AMBIGUOUS. The module abstains instead of guessing.
- A bare form such as `12.480` is read only through `read_chainage_in_context`, where the column header names a chainage (TODO P2-30).
- Claim IDs are a content hash of document, revision, page, table, row and column, so re-running extraction gives the same IDs.
- A column that does not map to a canonical field is returned as an unmapped header for the officer. It is not guessed.
- Empty states are recorded as states. A blank cell is not zero.
