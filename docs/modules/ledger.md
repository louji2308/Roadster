# Ledger (L1B)

Purpose: turn extraction output into the claim spine and keep it, exactly. Every downstream
number is copied from a source token, held as `Decimal`, and anchored back to a page/cell.
Nothing here decides compliance, severity or precedence.

## Modules

| Module | Does | Refuses to |
|---|---|---|
| `ledger/chainage.py` | Parses `Km 12+340`, `12.340 km`, `12340 m`, spans (`to`, hyphen, en dash), formats the canonical `Km 12+340` | Guess when a token is malformed, ambiguous (`12,340`, `12+1340`), reversed or out of range — raises/returns `ParseProblem(reason, raw)` |
| `ledger/numbers.py` | Reads quantities (`1,250.50`, `Rs. 1,800`, `(1,234.50)`, `8%`, `340 cum`) as `Decimal` | Guess a separator (`12,50`) or a broken decimal (`1.2.3`) — returns `ParseProblem` |
| `ledger/empty.py` | Maps NIL / MISSING / UNREADABLE / NOT_SUPPLIED tokens to `models.EmptyState` | Treat an unrecognised blank as zero — it stays `None` unless the cell is empty (`MISSING`) |
| `ledger/claims.py` | Table → C1 `Claim`s: header row mapped to canonical fields, one claim per mapped cell, `UNREADABLE`/`MISSING`/`NIL` claims when the cell says so, unmapped headers returned as `UnmappedHeader` | Invent a field for a header it cannot map, or emit a claim with no value and no empty state |
| `ledger/db.py` | SQLAlchemy 2 schema for the twelve C1 tables on SQLite, WAL + `synchronous=NORMAL` + `foreign_keys=ON` per connection | Store a quantity as `REAL` — payloads are canonical JSON, so Decimals stay exact text |
| `ledger/repository.py` | `Repository` CRUD returning C1 models; `LedgerSnapshot` for the workbench; detail readers for refutations and reviews | Raise on an empty ledger — unknown id → `None`, empty table → `()` |

## Tables (plan decision)

`projects`, `assets`, `documents`, `claims`, `candidates`, `refutations`, `findings`,
`reviews`, `coverage_records`, `provisions`, `rule_cards`, `templates` — snake_case plural of
the C1 class, `id` text primary key. Each row keeps the C1 payload verbatim plus the scalar
columns the workbench filters on (`findings.severity`, `reviews.status`, …). Re-ingest is an
upsert by id, so a re-run cannot duplicate a claim.

## Claim ids

`sha256(doc_id \0 revision \0 page \0 table \0 row \0 column)`: the same cell of the same
revision always yields the same id, so findings stay stable across re-runs. `entity_key` is
the row (`doc#p1#t0#r3`), so claims that belong to one asset can be grouped.

## Validation logic

- Chainage: `Decimal` metres from the datum; `m`, `km`, combined `km+m`, labelled forms;
  metre field `>= 1000` is `AMBIGUOUS`, an end before a start is `REVERSED`.
- Quantities: one decimal point, recognised thousands grouping only (Western `1,234,567`,
  Indian `12,34,567`), accounting parentheses are negative, unit/currency/percent decoration
  stripped.
- Empty states are recorded, never coerced: a blank cell is `MISSING`, `NIL` is not `0`.
- Anchors carry `doc_id`, `revision`, page/cell location, extractor and confidence.

## Limits

- Header mapping is a synonym vocabulary plus a typo fallback above `0.9` similarity; a
  column that stays unmapped needs an officer's map decision (C3 `POST /api/unmapped-headers`).
- PDF bbox is `(0,0,0,0)` when the extractor supplies no geometry; the page is still cited.
- SQLite is single-writer; the API opens the same file read-mostly with WAL.
- No sample content is ever used as test data; fixtures are synthetic.

## Evidence (P1)

`uv run pytest tests/ledger tests/match -q` — 300+ cases: 68 header cases, 16 numeric-read
cases, table→claims builder cases, 12 matcher cases, repository round-trips, empty-database
behaviour, and 200-example Hypothesis round-trips for `format→parse→format`.
