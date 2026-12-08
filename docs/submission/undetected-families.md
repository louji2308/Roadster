# Defect families not yet detected on synthetic seed-0

Status: measured on `main` at 6850cb1 (synthetic seed-0 only; no sample content).
Commands run in this worktree:

- `uv run roadster run --seed 0` (after deleting `artifacts/e2e/run.json`): 11 documents, 9 read, 2 abstained; 619 claims, 105 empty; 74 candidates; 66 findings.
- `uv run python tools/diagnose_defects.py` → `artifacts/assure/diagnose.txt` (23 expected-defect rows: 14 MATCHED, 9 not matched).

Only counts, rule ids and family ids appear here. "Not verified" marks a cause that was not checked.

## Summary

| Family | Rule(s) that should fire | Rule(s) in code | Fires on seed-0? | Cause (short) |
|---|---|---|---|---|
| D02 numerals vs words | `PREC-NUMERAL-WORDS` (`roadster/engines/extra_b`) | yes | yes (now detected, CONFLICT) | matched D02-01 on this run; the earlier cause no longer applies |
| D05 basis mixing | `BASIS-MIX` (`roadster/engines/extra_b`) | yes | no (0 candidates) | no claim with `basis = EXISTING` (basis counts: UNKNOWN 477, DESIGN 140, EXISTING 0) |
| D08 missing structure | `STRUCTURE-MISSING` (`extra_b`), `CONS-STRUCTURE-ABSENT` (`roadster/engines/consistency`) | yes | yes, but verdict INCONCLUSIVE | candidate has one claim; Skeptic requires two resolved claims |
| D09 extra structure | `STRUCTURE-EXTRA` (`extra_b`) | yes | yes, but verdict INCONCLUSIVE | same as D08 |
| D12 BOQ duplicate | `BOQ-DUPLICATE` (`roadster/engines/boq`) | yes | yes, but verdict INCONCLUSIVE | not verified: why the Skeptic abstains |
| D16 sheet gap / empty slide | none (`SHEET-GAP`, `SLIDE-EMPTY` appear only in `roadster/assure/mapping.py`) | no | no | no engine emits these ids |
| D17 workbook error / hard-code | `D17-ERRCELL`, `D17-OVERRIDE` (`roadster/engines/workbook`, `sample_aware.workbook`) | yes | no | no `workbook_cell` claims, no `formula`/`error` attributes |
| D19 KMZ spacing | `D19-SPACING` (`roadster/engines/kmz`, `sample_aware.kmz`) | yes | no | no `PLACEMARK` claims |

## D02 — numerals not equal to words

**Defect, plain words.** The report states an amount in words and in figures; the two disagree (manifest family D02, "Numerals not equal to words").

**Rule.** `PREC-NUMERAL-WORDS`, emitted by engine `extra_b` (`roadster/engines/extra_b/__init__.py`). It needs, for one document and one entity key, claims with attributes `cost_in_words` (with `value_text`) and `cost_in_figures` (with `value_decimal`).

**Status on this run: detected.** The rule emits one candidate, the Skeptic raises it as CONFLICT, and `diagnose.txt` matches it to `D02-01`. An earlier run had zero candidates for this rule. The change was not investigated; the earlier cause analysis no longer describes the current run.

## D12 — BOQ duplicate

**Defect, plain words.** A bill-of-quantities item appears twice (manifest family D12, "BOQ duplicate").

**Rule.** `BOQ-DUPLICATE`, emitted by engine `boq` (`roadster/engines/boq/__init__.py`).

**Seed-0 output.**
- `BOQ-DUPLICATE`: 1 finding, verdict INCONCLUSIVE, severity ADVISORY, two claims.
- `diagnose.txt` row `D12-01`: `verdict not raised: INCONCLUSIVE`.

**Reason.** Not verified: why the Skeptic returns INCONCLUSIVE for this candidate.

## D05 — basis mixing (existing vs design)

**Defect, plain words.** A report locates a structure by its existing-ground chainage inside a design table. The same structure has a different design chainage in the schedule.

**Rule.** `BASIS-MIX`, emitted by `extra_b`. It needs a `SCHEDULE_A` claim with `basis = EXISTING` and `entity_type = STRUCTURE`, `attribute = chainage`, matched to a `REPORT` claim with `basis = DESIGN` and an equal chainage.

**Seed-0 output.**
- Candidates for `BASIS-MIX`: 0.
- Claim basis counts: `UNKNOWN` 477, `DESIGN` 140, `EXISTING` 0. The rule's precondition is never met.
- `diagnose.txt` row `D05-01`: `family mismatch: rule=CHAIN-NON-MONOTONIC family=chainage_checks` on REPORT/p5 (both anchors). That is one of 37 `CHAIN-NON-MONOTONIC` findings, none of them in family D05.

**Likely reason (evidence: basis counts).** No claim is ever tagged `EXISTING`, so the basis rule cannot fire. Not verified: whether the schedule extractor is supposed to set `EXISTING` and fails, or whether the seed-0 schedule carries no existing-basis chainage at all.

## D08 — missing structure

**Defect, plain words.** A structure listed in Schedule B is absent from the report's structures table.

**Rules.** `STRUCTURE-MISSING` (`extra_b`, one candidate per key in schedule but not report) and `CONS-STRUCTURE-ABSENT` (`consistency`, `_structure_sets`). Both are mapped to D08 in `roadster/assure/mapping.py`.

**Seed-0 output.**
- `STRUCTURE-MISSING`: 1 finding, verdict INCONCLUSIVE, severity ADVISORY.
- `CONS-STRUCTURE-ABSENT`: 2 findings, verdict INCONCLUSIVE.
- Refutation outcomes on all three: `CLEARED` (READ) or `NOT_APPLICABLE`. None is `REFUTED`.
- `diagnose.txt` row `D08-01`: `verdict not raised: INCONCLUSIVE`. The overlap with the manifest anchors is correct; only the verdict blocks the match.

**Cause (evidence: candidate size and `challenge()` code).** `extra_b` and the consistency engine emit candidates with one claim id (`claim_ids=[schedule[key][0]]`). In `roadster/skeptic/engine.py` (`challenge`), `complete = not missing and len(group) >= 2`; with one claim `complete` is False, and `assign_verdict` returns INCONCLUSIVE before any refutation is considered. So the rule is detecting the defect but the Skeptic abstains.

## D09 — extra structure

**Defect, plain words.** The report lists a structure that no schedule proposes.

**Rule.** `STRUCTURE-EXTRA`, emitted by `extra_b` (one candidate per key in report but not schedule).

**Seed-0 output.**
- `STRUCTURE-EXTRA`: 1 finding, verdict INCONCLUSIVE, severity ADVISORY.
- `diagnose.txt` row `D09-01`: `verdict not raised: INCONCLUSIVE`.
- Refutations: `CLEARED` or `NOT_APPLICABLE`; none `REFUTED`.

**Cause (evidence: same as D08).** One claim id per candidate, so `complete` is False and the verdict is INCONCLUSIVE. Not verified: whether an `INCONCLUSIVE` verdict for D09 is the intended output of the design (the mapping treats the family as a CONFLICT with MINOR severity in `roadster/synth/defects.py`).

## D16 — sheet gap / empty slide

**Defect, plain words.** A report page sequence skips a number, or a slide has a title and no content.

**Rule.** None. The mapping table `roadster/assure/mapping.py` names `SHEET-GAP` and `SLIDE-EMPTY` for family D16, but no engine emits either id (grep of `roadster/`, `policy/`, `registry/`: mapping only).

**Seed-0 output.** `D16-02`: no finding on the anchor document. `D16-01`: `family mismatch: rule=CONS-EDITION-MISMATCH` (coincidental overlap).

**Reason.** Not implemented. The manifest family is "Sheet gap / empty slide" (`roadster/synth/defects.py`). No rule was written for it.

## D17 — workbook error cell / hard-coded override

**Defect, plain words.** A cost workbook cell shows an error value (for example `#REF!`) that feeds a computed amount, or a constant overrides a formula column.

**Rules.** `D17-ERRCELL` and `D17-OVERRIDE`, emitted by the sample-aware engine `sample_aware.workbook` (`roadster/engines/workbook/engine.py`). The mapping table uses other ids (`WORKBOOK-ERROR-CELL`, `WORKBOOK-HARDCODE`) that nothing emits, so the mapping never matches the emitted ids.

**Seed-0 output.**
- Candidates with `D17-` ids: 0.
- `diagnose.txt` rows `D17-01`, `D17-02`: `no finding with family D17 on anchor document (6 other findings there)`.
- Claim entity types: no `workbook_cell`. Claim attributes: no `formula`, `error` or `value`.

**Reason (evidence: input shape).** The engine reads only `workbook_cell` claims with `formula`/`error`/`value` attributes. Seed-0 yields none, so the engine runs and emits nothing. Not verified: whether the workbook extractor is meant to produce `workbook_cell` claims for the seed-0 workbooks.

## D19 — KMZ marker spacing vs chainage

**Defect, plain words.** Placemarks in the KMZ are spaced differently from the chainages in the schedule.

**Rules.** `D19-SPACING`, emitted by `sample_aware.kmz` (`roadster/engines/kmz/engine.py`). The mapping uses `KMZ-SPACING`, which nothing emits.

**Seed-0 output.**
- Candidates with `D19-` ids: 0.
- `diagnose.txt` row `D19-01`: `family mismatch: rule=ARITH-DERIVED-LENGTH family=arithmetic` (coincidental overlap on REPORT/p3 and SCH_B/p1).
- Claim entity types: no `PLACEMARK`. The engine needs at least 3 placemarks (`MIN_MARKERS = 3`) plus `STRUCTURE` claims.

**Reason (evidence: input shape).** No placemark claims exist in seed-0, so `_markers` returns fewer than 3 and the engine emits nothing. Not verified: whether the KMZ extractor fails on the seed-0 KMZ or the engine receives no claims at all.

## Unmatched raised findings (not part of the four families)

From `diagnose.txt` "raised findings with no defect anchor": 37 `CHAIN-NON-MONOTONIC`, 3 `PREC-AMBIGUOUS`, 3 `CONS-ATTRIBUTE-DRIFT` (mapped D06), and single findings of several other rules. These are not counted as misses here.

## Compliance

Counts, rule ids and family ids only. No cell text, chainage values or document names are quoted. Findings and claims were read with a structure-only script (keys, counts, verdicts, refutation outcomes).
