# Validation: rules, verdicts and tests

Prototype; confers no right or preference in any NHAI procurement.

Every finding carries MACHINE-GENERATED — FOR OFFICER REVIEW. Severity comes only from `policy/severity.yaml`, keyed on rule id. No engine sets severity, and no model is consulted.

Test counts below were run on 9 Dec 2026: `uv run --offline pytest tests/known_answers -o addopts="" -rxX` gave 50 passed and 2 xfailed (52 collected). `tests/engines/test_precedence_table.py` and `test_precedence_ambiguity.py` gave 9 passed.

## 1. How a finding is made

1. An engine emits a candidate for a rule id (`roadster/engines/*`). A candidate names its claims and a reason code.
2. The Skeptic runs seven refutation tests (`roadster/skeptic/refutations.py`).
3. The Skeptic assigns one of six verdicts (`roadster/skeptic/verdict.py`).
4. Severity is the less severe of the rule's base severity and its cap. The cap is set by provenance. Provenance C caps at ADVISORY. Provenance A or B allows CRITICAL, but CRITICAL needs two agreeing reads and no refutation that fires; otherwise it becomes MAJOR (`assign_severity`, `critical_allowed`).
5. Confidence is a level (HIGH, MEDIUM or LOW), not a probability (`confidence_level`).

Rules with no rule card (the arithmetic, count and chainage rules) get provenance A from `INTERNAL_PROVENANCE` in `roadster/pipeline/run.py`, because the governing source is the DPR itself. Rule-card rules take the card's provenance.

## 2. Rule ids

Twenty-five rule ids appear in `policy/severity.yaml`. The table lists eighteen of them and the three added in P10-08 (STRUCT-MISSING, SPAN-LIMIT, CLEARANCE-LIMIT); XREF-DANGLING, REVISION-CHANGE, UNIT-MISMATCH and ALIGNMENT-LENGTH are not yet in it. Each has a known-answer case in `tests/known_answers/test_rules.py`: a defective input that must fire and a corrected input that must stay silent. One test checks that every rule id has a case.

| Rule id | What it checks | Engine | Base | Cap without A or B | Known-answer case |
|---|---|---|---|---|---|
| ARITH-TOTAL | An amount, a subtotal or a length pair disagrees with the recomputed value at 2 dp, ROUND_HALF_UP | arithmetic | CRITICAL | MINOR | `_arith_total` |
| NUM-WORDS | A figure and its wording in words disagree | arithmetic, extra_b | MINOR | MINOR | `_num_words` |
| DERIVATION | The stated project length disagrees with (end − start) / 1000 km from the chainage limits | arithmetic, derivation | MINOR | MINOR | `_derivation` |
| CHAIN-ORDER | A chainage falls back down the table | chainage_checks | MAJOR | MINOR | `_chain_order` |
| CHAIN-LIMIT | A design chainage lies outside the project limits | chainage_checks, extra_a | MAJOR | MINOR | `_chain_limit` |
| INTERVAL-GAP | A gap or overlap between consecutive intervals, a reversed interval, or a repeated interval id | chainage_checks, interval | MAJOR | MINOR | `_interval_gap` |
| COUNT-MISMATCH | A count differs from the majority value, or a structure is absent from one document | consistency, extra_a, extra_b | MAJOR | MINOR | `_count_mismatch` |
| ATTR-DRIFT | The same attribute differs across documents at the same location | consistency | MAJOR | MINOR | `_attr_drift` |
| BASIS-MIX | An existing-basis and a design-basis chainage carry the same value across documents | consistency, extra_b | MAJOR | MINOR | `_basis_mix` |
| EDITION-CITE | Documents cite different editions of one standard | consistency, compliance | MINOR | MINOR | `_edition_cite` |
| CODE-LIMIT | A measured value breaches a provision in force at the DPR date | compliance | MAJOR | MINOR | `_code_limit` |
| BOQ-DUP | The same item code appears twice with the same unit, quantity and rate; total lines are excluded | boq | MAJOR | MINOR | `_boq_dup` |
| BOQ-UNIT | The same item code is given two units | boq | MINOR | MINOR | `_boq_unit` |
| BOQ-QTY-LENGTH | A quantity differs from its declared length times width | boq | MAJOR | MINOR | `_boq_qty_length` |
| IDENTITY | A document states a project code that differs from the strict-majority code | identity | MAJOR | MINOR | `_identity` |
| WORKBOOK-ERROR | An error cell, a subtotal that does not recompute, or a hard-coded value in a formula column; formulas are not evaluated | workbook | MAJOR | MINOR | `_workbook_error` |
| KMZ-SPACING | A KMZ marker's spacing residual is above 10 m | kmz | ADVISORY | MINOR | `_kmz_spacing` |
| PREC-AMBIGUOUS | Two documents conflict and no single schedule governs under `registry/precedence.yaml` | precedence | MINOR | MINOR | `_precedence` |
| STRUCT-MISSING | A structure (type and chainage) has no counterpart in another document that lists at least 3 structures of that type and nothing within 100 m; a structure within 100 m is abstained, revisions of one document are not compared | structures | MINOR | MINOR | `tests/engines/test_structure_checks.py` |
| SPAN-LIMIT | Cannot run: no provision gives a span limit. Recorded as an abstention with its reason, never as a clean result | structures | MINOR | MINOR | `tests/engines/test_structure_checks.py` |
| CLEARANCE-LIMIT | Cannot run: no document yields a vertical clearance claim and no provision gives a limit. Recorded as an abstention | structures | MINOR | MINOR | `tests/engines/test_structure_checks.py` |

Rule-card rules use the card id as the rule id, with family CODE-LIMIT or EDITION-CITE (`roadster/engines/compliance/engine.py`). These four card ids are not in the known-answer suite.

| Card id | Status | Provenance | Test |
|---|---|---|---|
| RC-SHOULDER-WIDTH | ADVISORY_ONLY | C (ADVISORY only) | `tests/registry/test_compliance_engine.py` |
| RC-DESIGN-SPEED-RADIUS | DISABLED, not evaluated | C | none |
| RC-MAX-SUPERELEVATION | DISABLED, not evaluated | C | none |
| RC-GRADIENT-TERRAIN | DISABLED, not evaluated | C | none |

## 3. Verdicts (six)

- CONFLICT: two anchored values disagree. This is the default verdict.
- NON_COMPLIANT: the reason code is BELOW_THRESHOLD or NON_COMPLIANT.
- AUTHORITY_CONFLICT: the reason code is AUTHORITY_CONFLICT.
- LEGITIMATE_DIFFERENCE: a refutation fired and it reclassifies (BASIS, DEFINITION, SUBTOTAL or ROUNDING).
- INCONCLUSIVE: the candidate is incomplete, or a refutation fired that only downgrades (REVISION, READ or PROVISION).
- VERIFIED: defined in the contract and in the Skeptic's wording table, but `assign_verdict` never returns it. No code path produces it. Open.

## 4. Refutation tests (seven)

| Test | Refutes when | Effect when refuted |
|---|---|---|
| BASIS | The claims differ in basis (existing or design chainage) | Reclassify: LEGITIMATE_DIFFERENCE |
| REVISION | The claims cite different revisions | Downgrade: INCONCLUSIVE |
| DEFINITION | The claims measure different attributes; skipped for relation rules (ARITH-TOTAL, CHAIN-LIMIT, CHAIN-ORDER, INTERVAL-GAP, DERIVATION, BOQ-QTY-LENGTH, NUM-WORDS) | Reclassify |
| READ | A claim is UNREADABLE. It checks the empty state only; the second-extractor re-read in `docs/Idea.md` §6.4 is not implemented | Downgrade |
| PROVISION | Only for NON_COMPLIANT or BELOW_THRESHOLD candidates: no provision for the parameter is in force on the bid date | Downgrade |
| SUBTOTAL | The difference of two values equals another value in the set (a double-counted subtotal) | Reclassify |
| ROUNDING | The values agree at 2 dp under Clause 1.3 | Reclassify |

Tests: `tests/skeptic/test_refutations.py`. Hard negatives H02 and H03 also exercise SUBTOTAL and ROUNDING.

## 5. Precedence rows (registry/precedence.yaml; `docs/Idea.md` §6.2)

The engine's output is a prediction at DPR stage (`prediction_at_dpr_stage: true`). It is not a verdict under the executed agreement.

| Precedence row | Test | Status |
|---|---|---|
| Agreement over referred documents | removed from the Idea 6.2 table on 9 Dec 2026 (PLAN D-30); still in `registry/precedence.yaml` (P2-31 open) | not applicable |
| Clauses over schedules | none | not tested |
| Schedules over annexes | `test_row_schedules_over_annexes_issue_schedule_governs` | tested |
| Issue-relevant schedule over other schedule | only the ambiguity tests in `test_precedence_ambiguity.py` | partly tested |
| Specifications and standards over drawing description (Schedule D) | `test_row_specifications_over_drawing_note_schedule_d_governs` | tested |
| Written dimension over scaled dimension | removed from the Idea 6.2 table on 9 Dec 2026 (PLAN D-30); still in `registry/precedence.yaml` (P2-31 open) | not applicable |
| Words over numerals | `test_row_words_prevail_over_numerals_on_an_amount_mismatch` | tested |
| Clause 1.3 arithmetic (2 dp, ROUND_HALF_UP) | `test_row_arithmetic_recomputes_at_two_dp_round_half_up` | tested |
| No governing schedule (PREC-AMBIGUOUS) | `test_row_two_sources_without_a_governing_schedule_are_precedence_ambiguous` and `test_precedence_ambiguity.py` | tested |

## 6. Hard negatives (tests/known_answers/test_hard_negatives.py)

| ID | Legitimate difference that must stay silent | Status |
|---|---|---|
| H01 | An EXISTING-vs-DESIGN chainage difference explained by a station equation | NOT IMPLEMENTED (strict xfail). There is no station-equation model. The engines skip every EXISTING-vs-DESIGN chainage pair, so an unexplained gap is silent too |
| H02 | Clause 1.3 rounding explains a subtotal or line difference | passes (2 tests) |
| H03 | Total and carried-forward lines are not duplicate items | passes (2 cases) |
| H04 | Deck and carriageway widths under distinct attributes are not compared | passes |
| H04 (same label) | A width label shared by two different definitions | NOT IMPLEMENTED (strict xfail). There is no width-definition field, so ATTR-DRIFT fires |
| H05 | An older edition in force at the bid date is not inconsistent | passes (2 tests) |
| H06 | An explicit NIL table that agrees with zero is silent | passes (2 tests) |
| H07 | A Schedule D deviation overrides the general standard | passes |

## 7. Not implemented

- The residual-defect estimate in `docs/Idea.md` §6.10. No code computes it.
- The station-equation model (H01), the width-definition field (H04), and the second-extractor re-read (READ).
- Completeness rules (`docs/Idea.md` §6.11), drawing or GAD reading, and any rule outside the eighteen above.
