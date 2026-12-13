# Accuracy: what is measured and how

Prototype; confers no right or preference in any NHAI procurement.

Machine output is marked MACHINE-GENERATED — FOR OFFICER REVIEW. This file reports only what is measured. No accuracy percentage is claimed. Recall is not measured.

## 1. Current position (9 Dec 2026)

| Measure | Value | Source |
|---|---|---|
| Officer-verified precision | none yet (no reviews recorded) | `roadster/metrics/precision.py`; `/api/assurance/scoreboard` |
| Recall | not measured | `roadster/metrics/recall.py` |
| Known-answer tests | 50 passed, 2 xfailed (52 collected) | run on 9 Dec 2026, section 6 |
| Public-set run | 3 of 3 documents read; 0 candidates; 0 findings | `docs/STATUS.md` |
| Officer triage of the sample (H-08) | not done | `docs/LIMITATIONS.md` §1 |

## 2. Officer-verified precision

- Definition: confirmed divided by (confirmed plus not useful), counted over the run's reviewed findings. OPEN, RESOLVED and FOLLOW_UP do not count (`roadster/metrics/precision.py`).
- Interval: Wilson 95% (`roadster/metrics/wilson.py`).
- With no counted review, the value is "none yet" and the interval is null. Tests: `tests/metrics/test_precision.py` (zero, one and mixed reviews) and `tests/api/test_scoreboard_honest.py` (no reviews gives a null precision and "none yet"; a fixed set of reviews gives the expected label and interval).
- No value is entered by hand. The scoreboard computes precision from recorded review actions. Real precision needs H-08 (officer triage of the sample on H's machine).

## 3. Recall

- Recall reads "not measured" unless a labelled set exists in the private labels folder. The code checks that the folder has a file and never opens it (`roadster/metrics/recall.py`). Tests: `tests/metrics/test_recall_statement.py`.
- No labelled set is recorded in this repository.
- Recall by family with intervals (`docs/Idea.md` §6.10) is not implemented. Open.

## 4. Coverage certificate

The certificate reports, per rule, the counts in `docs/STATUS.md`: eligible, checked, unassessed, reviewed, unreadable pages and blocked findings (`roadster/metrics/certificate.py`; `tests/metrics/test_coverage_certificate.py`).

Public run: eligible 236, checked 236, unassessed 0, reviewed 0, unreadable pages 0, blocked findings 0. The "checked" count is what the certificate reports. It is not evidence that any finding is correct. A complete coverage count with zero findings is still not evidence of a clean document (TODO P3-18).

## 5. Runtime and abstention

- Runtime: 145.0 s for the public run (`docs/STATUS.md`).
- Abstention, from the same run: documents abstained 0; pages abstained 0; claims in state UNREADABLE 181.
- These counts are not compared with any labelled set.

## 6. Known-answer tests

Each rule id has a tiny defective input that must fire and a corrected input that must stay silent (`tests/known_answers/test_rules.py`). The inputs are built in code with placeholder identifiers. They are not DPR documents, and they say nothing about accuracy on real DPRs.

Run on 9 Dec 2026 with `uv run --offline pytest tests/known_answers -o addopts="" -rxX`:

- 50 passed and 2 xfailed, 52 collected.
- 37 tests cover the 18 rule ids (fire, silent, and one check that every rule id has a case).
- 3 tests are cross-document (`tests/known_answers/test_cross_document.py`).
- 12 tests are hard negatives (`tests/known_answers/test_hard_negatives.py`). Two of them are the strict xfails H01 and H04 (same label).

Precedence: `tests/engines/test_precedence_table.py` and `test_precedence_ambiguity.py` gave 9 passed on the same day.

## 7. Public-set run

From `docs/STATUS.md` only (run `run-6eb6e1e6f141`, project PUBLIC-01, mode REAL):

- Documents: 3 attempted, 3 read, 0 abstained. Pages: 236 read, 0 abstained.
- Claims by state: VALUE 1109; NIL 220; MISSING 2357; UNREADABLE 181; NOT_SUPPLIED 0.
- Candidates 0; findings 0; blocked findings 0. One document has an unconfirmed type.

A zero result means the engines had nothing to compare on these three files. The causes are in `docs/LIMITATIONS.md` §3. The run shows that the pipeline completes end to end. It is not a measure of recall or precision.

## 8. Known misses and open risks

- **H01, station equation (miss, by design today).** EXISTING-versus-DESIGN chainage pairs are skipped, so a real gap in that pair is silent too. Test: strict xfail.
- **H04, same label with different definitions (false positive).** ATTR-DRIFT fires on two different widths that share a label. Test: strict xfail.
- **Public set, zero candidates.** Whether this is a miss or a clean result is not known. Open (P3-18, P3-22).
- **Chainage false matches across documents.** Open (P3-23).
- **Rule cards are provenance C.** Their output is ADVISORY and cannot raise MAJOR or CRITICAL (`docs/VALIDATION.md` §2). Open until H-07 and P3-13.
- **Borderless tables are read only where a guard agrees, and then at confidence LOW** (section 9a: 20 of 20 cells on a constructed page; on the first 60 pages of each public PDF, 0 pages with ruled tables changed and no page gained a table). A grid inferred from word alignment can still mis-assign a word that overhangs a column; a grid that cuts a word in two is refused. Not measured on real DPR pages.
- **Unreadable claims.** 181 claims are UNREADABLE in the public run, and no OCR is used. Whether these hide defects is not measured.
- **Confidence.** The categories are not calibrated against any labelled outcome.

## 9a. Ablation and layout stress (constructed inputs, 13 Dec 2026)

These two checks use documents generated in code by `tools/stress_set.py`. They are not DPRs and not product results: they show that the machinery behaves as described, and nothing here says anything about accuracy on real DPRs. Counts only.

**Ablation.** A two-document package (a schedule listing four bridges, a report listing five with one span changed and one bridge absent) is run in full and then once per rule family with that family switched off (`tools/ablate.py`). A disabled family is shown as not checked in coverage, never as clean.

| Family switched off | Candidates removed | Findings removed |
|---|---|---|
| ATTR-DRIFT | 1 | 1 |
| PREC-AMBIGUOUS | 1 | 1 |
| STRUCT-MISSING | 3 | 3 |

Full run: 5 candidates, 5 findings. The three counts add to 5, so each family accounts for its own candidates and no other.

**Layout stress.** One page per layout, built in code, with a 5-row by 4-column table (20 cells; the two-column page holds two such tables). The table reader (`read_pages`) is run on each page.

| Layout | Cells expected | Cells read | Tables found | Result |
|---|---|---|---|---|
| ruled (baseline) | 20 | 20 | 1 | full |
| rotated page (/Rotate 90) | 20 | 20 | 1 | full |
| two columns | 40 | 40 | 2 | full |
| borderless (text aligned, no lines) | 20 | 20 | 1 | full (inferred grid) |

A borderless table is read by the inferred-grid fallback (PLAN D-63): only on a page where the ruled reader found nothing, only when at least three lines split into three or more word groups, and only when the grid passes the guard (at least 3 rows and 3 columns, 80% of rows filled across, short cells, no column edge through a word). Its cells carry confidence 0.6, so a finding resting on one reads at level LOW. Public check (counts only, first 60 pages of each of the 11 public PDFs): 0 pages with ruled tables or other page fields changed; 15 candidate pages before the extra tests, 4 after the prefilter and size test, 0 after the word-split test, so no public page gained a table. The constructed borderless page is read in full, which is a result on a layout built to be easy, not on real DPR pages.

Reproduce: `uv run python tools/stress_set.py <folder outside the repository>`.

## 9. What would change this

- H-08: an officer runs the sample on a local machine, confirms or marks each finding not useful, and the scoreboard then shows precision with its interval.
- A labelled set kept outside the repository would allow recall by family (not built).
- Primary-sourced rule cards (H-07, P3-13) would decide which rules may raise MAJOR or CRITICAL.
