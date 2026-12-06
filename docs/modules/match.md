# Match (L1B)

Purpose: decide which canonical field a table header means and which ledger asset a table row
describes. Both decisions are deterministic, rule-driven and local: no model chooses a field,
a match or a chainage.

## Modules

| Module | Does | Refuses to |
|---|---|---|
| `match/normalise.py` | Casefold, strip punctuation, expand BOQ abbreviations (`Qty`→`quantity`), split a unit suffix (`Qty (cum)`) | Treat a unit token as part of a field name |
| `match/canonical_fields.yaml` | The canonical vocabulary v0: 29 fields × synonyms, `kind` (`text`, `decimal`, `integer`, `unit`, `chainage`, `span`, `enum`) | Carry a synonym that maps to two fields — loading fails |
| `match/canonical.py` | Loads and validates the vocabulary; resolves an observed header: exact synonym → token cover → typo similarity `>= 0.9` | Map below the threshold, on a tie between two fields, or a synonym made only of stopwords |
| `match/headers.py` | Maps a whole header row: column → field + unit, and returns the unmapped headers | Invent a field for a column an officer has not mapped |
| `match/entity_rules.yaml` | Rule table: `asset_type`, `keywords`, `tolerance_m` | Use a tolerance as a scaled-drawing measurement |
| `match/entities.py` | Ties rows to `Asset`s: keyword rule (longest keyword wins) then chainage within tolerance, nearest asset, each asset once | Force a match outside tolerance, break a tie, or match a row with no chainage |

## Resolution order (header)

1. exact synonym on the normalised header (`Qty (cum)` → `Qty`);
2. token cover: every meaningful synonym token present (`Remarks/Observations` → `remarks`);
3. typo fallback: a single field with `difflib` similarity `>= 0.9` and both strings at least
   six characters (`Chainage Locaton` → `chainage`);
4. otherwise unmapped. The header is reported in `UnmappedHeader(doc_id, observed_header,
   occurrences)` for the workbench to map, and the column produces no claims.

## Matcher reasons

| Reason | Meaning |
|---|---|
| `NO_RULE` | No keyword names an asset type for this row |
| `RULE_AMBIGUOUS` | Two rules match equally well (same longest keyword) |
| `NO_CHAINAGE` | The row has no readable chainage, so it cannot be located |
| `NO_ASSET` | No asset of that type within the rule's tolerance (or all are taken) |
| `AMBIGUOUS` | Two assets are equally close — the matcher abstains |

Unmatched assets are listed too, so coverage can say what the ledger holds but the schedule
never mentioned. `delta_m` is the signed row-minus-asset difference in metres (`Decimal`).

## Validation and evidence (P1)

- Vocabulary: 29 fields, ~110 synonyms, no duplicate binding; a bad name/kind/empty synonym
  raises `VocabularyError` at load, not at use.
- Header cases: 68 table-driven rows in `tests/ledger/test_headers.py` (mapped, unmapped,
  unit-suffixed, typo-above-threshold, typo-below-threshold, short-header abstention).
- Matcher cases: 12 in `tests/match/test_entities.py` (tolerance, nearest, tie, asset reuse,
  keyword boundary, rule validation, determinism).

## Limits

- A synonym list is a vocabulary, not a language model: an unseen wording stays unmapped and
  waits for an officer. That is the intended failure mode.
- The typo fallback compares whole strings; a transposed two-word header may need an explicit
  synonym.
- Tolerances are reading tolerances (25 m for a structure, 500 m for a pavement layer). They are
  stated in YAML and are never derived from a drawing scale.
