# Module: roadster/engines

## Purpose

Deterministic rule engines. Each engine reads the claims in a run and emits Candidates. An engine never sets a verdict, severity or confidence. The Skeptic does that (see `skeptic.md`). Each subpackage exposes a module-level `engine` object, registered with `register_engine`. `pipeline/engines.py` finds them by scanning `roadster.engines`.

## Main entry points

| Subpackage | Rule IDs emitted | What it checks |
|---|---|---|
| `arithmetic` | ARITH-TOTAL, NUM-WORDS | Decimal recompute of totals to 2 dp, ROUND_HALF_UP; numerals against words. `q2`, `words_to_amount`, class `Arithmetic`. |
| `boq` | BOQ-DUP, BOQ-UNIT, BOQ-QTY-LENGTH | Duplicate items, unit mismatch, quantity against length times width, per workbook. Class `Boq`. |
| `chainage_checks` | CHAIN-LIMIT, CHAIN-ORDER, INTERVAL-GAP | Chainage outside project limits, TCS gaps and overlaps, row order. `project_limits`, class `ChainageChecks`. |
| `compliance` | CODE-LIMIT, EDITION-CITE | Rule cards evaluated against claims. Class `ComplianceEngine`. |
| `consistency` | BASIS-MIX, ATTR-DRIFT, COUNT-MISMATCH, EDITION-CITE | Cross-document comparison on the chainage spine. Class `Consistency`. |
| `derivation` | DERIVATION | Stated project length against chainage limits. `claims_from_pages`, class `DerivationChainEngine`. |
| `extra_a` | CHAIN-LIMIT, COUNT-MISMATCH, EDITION-CITE | Independent cross-document checks. Class `ExtraA`. |
| `extra_b` | NUM-WORDS, BASIS-MIX, COUNT-MISMATCH | Additional cross-document candidates. Class `ExtraB`. |
| `identity` | IDENTITY | Project-code consensus and outlier documents. `ProjectIdentityEngine`; claim builders in `claims.py`. |
| `interval` | INTERVAL-GAP | Gaps, overlaps, length mismatch, duplicate interval IDs. `IntervalCoverageEngine`. |
| `kmz` | KMZ-SPACING | Placemark positions against scheduled chainages. `KmzSpacingEngine`. |
| `precedence` | PREC-AMBIGUOUS | Which source governs, from `registry/precedence.yaml`. `PrecedenceRegistry`, `PrecedenceEngine`, `load_precedence`. |
| `workbook` | WORKBOOK-ERROR | Error cells, sub-total recomputation, hard-coded overrides. `WorkbookIntegrityEngine`; `claims_from_workbook`. |

Shared input: `RunContext` (`pipeline/engines.py`) with claims, provisions, project code, bid date, document types and mode.

## Inputs

Claims from the ledger, the provision registry, and the run context.

## Outputs

`Candidate` objects: `rule_id`, `family`, `claim_ids`, `reason_code`, `mode`. Engines also return notes when they fail.

## Rules and limits

- Engines emit Candidates only. Severity and verdict come from `policy/severity.yaml` and the Skeptic.
- `SUB-TOTAL` and `CARRIED-FWD` are row codes in workbooks and BOQ tables, not rule IDs.
- `extra_a`, `extra_b`, `consistency` and `compliance` share rule IDs such as COUNT-MISMATCH and EDITION-CITE. Duplicate findings are dropped in the Skeptic by a stable hash of rule ID and claim IDs.
- The KMZ engine keeps chainage as Decimal. Its only `float` use is in the geodesic distance helper (lines 57 to 59 of `kmz/engine.py`).
- Arithmetic compares both sides rounded to 2 dp, so a difference that disappears at 2 dp is not a candidate.
- The seven refutation tests and their positive and negative cases are in `tests/skeptic/`.
- Five engine modules (`derivation`, `identity`, `interval`, `kmz`, `workbook`) register under names with the prefix `sample_aware.`. The prefix is a naming leftover. It does not point to any data path.
