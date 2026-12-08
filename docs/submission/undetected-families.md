# Defect families not detected on synthetic seed 0

Status: measured 2026-12-08 on `main` at `ecb2570`. Synthetic seed 0 only. No sample content.

Commands, run from the repository root:

- `uv run roadster run --seed 0`: 11 documents, 9 read, 2 abstained; 619 claims; 74 candidates; 66 findings.
- `uv run python tools/diagnose_defects.py` writes `artifacts/assure/diagnose.txt`: 23 expected defect IDs, 14 matched, 9 not matched.

Only counts, rule IDs and family IDs appear here. Cause statements are marked "Measured" when a
count or code location was checked, and "Not verified" otherwise.

## Summary

| Family | Rule IDs that should fire (code) | Result on seed 0 | Cause |
|---|---|---|---|
| D05 basis mixing | `BASIS-MIX` (`roadster/engines/extra_b`) | No finding | Measured: 0 claims with `basis = EXISTING` (UNKNOWN 479, DESIGN 140). Only `CHAIN-NON-MONOTONIC` overlaps the defect's pages. |
| D08 missing structure | `STRUCTURE-MISSING` (`extra_b`), `CONS-STRUCTURE-ABSENT` (`consistency`) | No finding | Measured: neither ID appears in the run's findings. Only `ARITH-DERIVED-LENGTH` overlaps. Not verified why the rule does not fire. |
| D09 extra structure | `STRUCTURE-EXTRA` (`extra_b`) | No finding | Same as D08. |
| D12 BOQ duplicate | `BOQ-DUPLICATE` (`roadster/engines/boq`) | 1 finding, `INCONCLUSIVE`, ADVISORY | Measured: the Skeptic returns INCONCLUSIVE, so the match is blocked. Why is not verified. |
| D16 sheet gap / empty slide | `SHEET-GAP`, `SLIDE-EMPTY` (named only in `roadster/assure/mapping.py`) | No rule | Measured: no engine emits these IDs. Only a coincidental `CONS-EDITION-MISMATCH` overlaps D16-01. |
| D17 workbook error / hard-code | Engine emits `D17-ERRCELL`, `D17-OVERRIDE` (`roadster/engines/workbook`). The mapping names `WORKBOOK-ERROR-CELL`, `WORKBOOK-HARDCODE`, which no engine emits. | No finding | Measured: 0 `workbook_cell` claims in the run. |
| D19 KMZ spacing | Engine emits `D19-SPACING` (`roadster/engines/kmz`). The mapping names `KMZ-SPACING`, which no engine emits. | No finding | Measured: 0 placemark claims in the run. Only `ARITH-DERIVED-LENGTH` overlaps. |

D02 (numerals vs words) is detected. `PREC-NUMERAL-WORDS` fires as CONFLICT and matches D02-01.

## Per-family notes

### D05

`BASIS-MIX` needs a `SCHEDULE_A` claim with `basis = EXISTING`. The run has none, so the rule
cannot fire. Not verified: whether the schedule extractor should set `EXISTING` for seed 0.

### D08 and D09

Both rules are emitted by `extra_b` and the consistency engine, but neither appears in this run's
findings. The seed-0 mapping still lists them under D08 and D09. Not verified: whether the rules
are skipped by a precondition or fail silently.

### D12

`BOQ-DUPLICATE` yields one INCONCLUSIVE finding with two claims. It is the only INCONCLUSIVE
finding in the run. Not verified: the reason the Skeptic abstains.

### D16

No engine emits `SHEET-GAP` or `SLIDE-EMPTY`. The family is not implemented.

### D17

The engine reads only `workbook_cell` claims. The run creates none. Not verified: whether the
workbook extractor should produce them for the seed-0 workbooks.

### D19

The engine needs at least three placemark claims (`MIN_MARKERS = 3`). The run has none. Not
verified: whether the KMZ extractor fails on the seed-0 KMZ or the engine receives no claims.

## Unmatched raised findings

The scoreboard reports 3 mapped raised findings with no anchor (`overall.unmatched_raised = 3`).
The diagnose output separately lists raised findings in mapped families with no defect anchor:
`D15-IDENTITY`, `D18-GAP`, `D18-OVERLAP` and `D20-DERIVATION`, one each. Not verified: how these
two lists correspond. Advisory findings (46, no defect family) are not counted as misses.

## Compliance

Counts, rule IDs and family IDs only. No cell text, chainage values or document names are quoted.
