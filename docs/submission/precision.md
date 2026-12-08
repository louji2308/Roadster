# Precision and recall on the synthetic seed-0 package

**MACHINE-GENERATED — FOR OFFICER REVIEW.** Synthetic package only (seed 0, `SYNTHETIC` watermark). No sample-derived value appears here.

Run: `run-a0c8b0135600`, produced with
`uv run roadster run --seed 0`,
`uv run roadster assure --findings artifacts/e2e/findings.json --extraction artifacts/e2e/extraction.json`
and `uv run python tools/advisory_adjudication.py`.
Raw outputs: `artifacts/assure/scoreboard.json` (B) and `artifacts/assure/adjudication.json` (A), both uncommitted.

This document reports two different precisions. They answer different questions and must not be substituted for each other.

| Name | Question answered | Who decides correctness | Reported value |
| --- | --- | --- | --- |
| **(A) Source-validated precision** | Does the raised finding's claim hold when the rendered source values are re-read? | `tools/advisory_adjudication.py`, reading the synthetic PDFs through ingest and the isolated extractor, not the finding's evidence values | 1 / 65 = 1.54% (conservative) |
| **(B) Automated scorer precision** | Does the raised finding land on a manifest anchor of its defect family? | `roadster/assure` anchor matching (page-level) | 16 / 19 = 84.21% |

---

## Finding counts for this run

| Item | Count |
| --- | --- |
| Findings produced | 66 |
| Raised (`CONFLICT` or `NON_COMPLIANT`) | 65 |
| Not raised (1 `INCONCLUSIVE`) | 1 |
| Mapped raised (have a defect family) | 19 |
| Advisory raised (no defect family, not in the scorer's precision) | 46 |

Advisory breakdown: CHAIN-NON-MONOTONIC 37 · PREC-AMBIGUOUS 3 · ARITH-DERIVED-LENGTH 1 · ARITH-WORDS-FIGURES 1 · CHAIN-OUTSIDE-LIMITS 1 · CONS-CHAINAGE-MISMATCH 1 · CONS-COUNT-MISMATCH 1 · CONS-EDITION-MISMATCH 1.

The earlier figure of 38 advisory findings came from an earlier run and is superseded. The current run has 46.

---

## (A) Source-validated precision

### Method

1. Take every raised finding (65).
2. Resolve each finding's claim IDs to their source locations (document, page, table row and column).
3. Re-read those rendered synthetic PDFs through pipeline ingest and the isolated PDF extractor. The script does not use the finding's own evidence values.
4. Apply a per-rule source check and record one decision per finding: `VALID`, `INVALID`, `DUPLICATE` (a second finding about the same source discrepancy, not a second defect) or `INCONCLUSIVE`.
5. Numerator: `VALID` only. Denominator: all raised findings, including `INCONCLUSIVE`.

### Result

| Decision | Count |
| --- | --- |
| VALID | 1 |
| INVALID | 37 |
| DUPLICATE | 4 |
| INCONCLUSIVE | 23 |
| **Total raised (denominator)** | **65** |

**Source-validated precision = 1 / 65 = 1.54%.**

- `INCONCLUSIVE` (23) stays in the denominator. It is 19 mapped findings plus 4 advisory findings (3 `PREC-AMBIGUOUS` and 1 `ARITH-WORDS-FIGURES`).
- `DUPLICATE` (4) is not counted in the numerator. These are the advisory consistency findings that repeat a mapped finding: ARITH-DERIVED-LENGTH, CHAIN-OUTSIDE-LIMITS, CONS-COUNT-MISMATCH and CONS-EDITION-MISMATCH.
- The one `VALID` is CONS-CHAINAGE-MISMATCH.
- All 19 mapped findings are `INCONCLUSIVE` in (A). The script does not independently adjudicate them, so this fraction is a floor, not an estimate of true precision.

### Evaluation coverage

Decided findings = `VALID` + `INVALID` + `DUPLICATE` = 42. Coverage = 42 / 65 = **64.62%**. The 23 undecided findings are all counted as unknown in the denominator.

---

## (B) Automated scorer precision

### Method

`roadster/assure/scoreboard.py` and `roadster/assure/mapping.py`:

- A raised finding is mapped to a defect family by its `rule_id` through `RULE_FAMILY`. Unmapped rules are listed as advisory and are not scored.
- A mapped finding is *anchored* when one of its evidence locations has the same `doc_id` and the same `page` as an anchor of a defect of that family. **Bounding boxes are ignored.** Sheet and cell are compared only for workbook evidence.
- Precision numerator = anchored raised findings. Denominator = mapped raised findings (19).
- Recall numerator = defects detected (each defect detected at most once). Denominator = expected defects of the non-hard-negative families (23).

### Result

| Measure | Numerator / denominator | Value | Wilson 95% |
| --- | --- | --- | --- |
| Precision | 16 / 19 | 84.21% | 0.6243 – 0.9448 |
| Recall | 14 / 23 | 60.87% | 0.4079 – 0.7784 |
| Hard negatives silent | 6 / 7 | 85.71% | 0.4869 – 0.9743 |

Unmatched mapped raised findings (scorer false positives) = 3 (`overall.unmatched_raised`; which rules they come from is not re-verified in this pass). False negatives = 9.

Recall misses (9): D05-01, D08-01, D09-01, D12-01, D16-01, D16-02, D17-01, D17-02, D19-01.

### Known limitation (B)

The scorer counts a finding as correct whenever a same-page anchor of the same family overlaps it. Consequences in this run:

- **Bounding boxes are ignored.** A finding on the right page but the wrong table or row is still counted as correct.
- **Duplicates count as correct.** The scorer reports 2 duplicate anchored findings (`overall.duplicate_anchored = 2`). For D18, 2 of its 4 mapped raised findings are anchored, and 2 defects are detected. Duplicate anchors add to the precision numerator without adding recall.
- **Shared pages can score a hard negative.** See the H05 section below.

Because of this, (B) is an upper-bound style automated score. (A) is the stricter check and currently cannot be claimed for mapped findings.

---

## Hard negatives and the H05 known failure

H05 is the hard negative for "governing older edition in force at the bid date". It must stay silent.

**Status: KNOWN FAILURE. H05 is not silent in this run.**

- Manifest anchors for H05-01: `anc-e729f559eaaa98c1` (SCH_D page 1) and `anc-88e3f212559523fd` (SCH_B page 1).
- Manifest anchors for D10-01: `anc-e729f559eaaa98c1` and `anc-5c7561d74da14436` (REPORT page 7).
- The engine `roadster/engines/extra_a` raises `EDITION-CITATION` (CONFLICT) between the SCH_D and REPORT citations. Its evidence pair is SCH_D/p1 and REPORT/p7.
- That finding shares the anchor `anc-e729f559eaaa98c1` with H05-01 on SCH_D page 1, so the scorer marks H05 as violated. The same finding is also anchored to D10-01 through `anc-5c7561d74da14436` on REPORT page 7.
- The advisory `CONS-EDITION-MISMATCH` finding sits on the same pages. It is not in the H05 mapping, so it is not counted there, and the adjudication marks it DUPLICATE.

### Impact on precision

- Raised findings matched to H05: **1** (the `EDITION-CITATION` finding).
- That finding is also a D10 anchored hit, so it sits in the 16 numerator. The reported precision of 16 / 19 is unchanged by the H05 violation, because the scorer reports hard-negative violations separately.
- For information only, and not a change to the scoring method: if H05 were treated as a false positive, precision would be 15 / 19 = 78.95%.

### Impact on recall

None. D10 is detected once, and the H05 violation does not change the detected count (recall stays 14 / 23).

### Regression tests for H05

Found by `grep H05` under `tests/` and the mapping/fixture files:

1. `tests/engines/test_seed0.py::test_hard_negative_h05_edition_in_force_at_bid_date_is_silent`
   - Asserts that no engine candidate contains the entity key `DEV-01` (a different standard, IRC:SP:73). It does not cover the H05 manifest anchors.
   - Status: **passes**.
2. `tests/engines/extra_a/test_extra_a.py::test_hard_negatives_and_limits`
   - Asserts `engine.run(ctx) == []`. The context holds the SCH_D citation (`anc-e729…`), the SCH_B bid-date anchor (`anc-88e3…`) and other claims, but **omits the REPORT citation (`anc-5c75…`)**. With only one citation claim, no pair exists, so the empty result is trivially true.
   - Status: **passes**.

**Both tests pass while H05 is not silent.** No assertion covers the H05 pair. The seed-0 run produces the `EDITION-CITATION` candidate that the scorer reports. Neither test was changed. Closing the known failure needs a test that feeds both citation claims and asserts no `EDITION-CITATION` candidate, or a decision on whether the H05 hard negative is wrong. Either is an O decision.

---

## Verification

Measured 2026-12-08 at `main` `ecb2570`:

- `uv run roadster run --seed 0`: 11 documents, 9 read, 2 abstained; 619 claims; 74 candidates; 66 findings.
- `uv run roadster assure ...`: scored, run `run-a0c8b0135600`; precision 16/19, recall 14/23, hard negatives silent 6/7.
- `uv run python tools/advisory_adjudication.py`: VALID 1, INVALID 37, DUPLICATE 4, INCONCLUSIVE 23.
- The two H05 tests above pass in the full suite run (`uv run pytest tests`, exit 0).
