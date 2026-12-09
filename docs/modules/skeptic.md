# Module: roadster/skeptic

## Purpose

The Skeptic turns engine Candidates into Findings. It tries to explain each candidate away with seven refutation tests, assigns a verdict, a severity (from policy) and a categorical confidence level, and checks the wording. No model is consulted.

## Main entry points

- `run(candidates, claims, ctx, policy)` (`engine.py`): returns Findings, deduplicated by stable ID.
- `challenge(candidate, index, ctx, policy)` (`engine.py`): one candidate to one Finding, or None when fewer than two readings exist.
- `finding_id(rule_id, claim_ids)` (`engine.py`): SHA-256 over the rule ID and sorted claim IDs.
- `run_checks`, `SkepticContext`, `Check` (`refutations.py`): the seven tests: `check_basis`, `check_revision`, `check_definition`, `check_read`, `check_provision`, `check_subtotal`, `check_rounding`.
- `assign_verdict`, `assign_severity`, `confidence_level`, `agreeing_reads`, `critical_allowed` (`verdict.py`).
- `load_policy`, `SeverityPolicy`, `RulePolicy` (`policy.py`): reads `policy/severity.yaml`.
- `check_wording`, `offending_tokens` (`scribe_check.py`).

## Inputs

- Candidates from `roadster/engines`, claims from the ledger, the `SkepticContext` (provisions, bid date, provenance per rule) and the severity policy.

## Outputs

`Finding` objects with: id, rule ID, family, verdict, severity, confidence level, evidence pair (two anchors), values, governing source or "not determined", provision reference, suggested action, refutation outcomes, model stamp (policy and engine versions), observation text and mode.

## Rules and limits

- Verdicts: CONFLICT, NON_COMPLIANT, AUTHORITY_CONFLICT, LEGITIMATE_DIFFERENCE, INCONCLUSIVE. `assign_verdict` never returns VERIFIED.
- A refutation that does not reclassify makes the verdict INCONCLUSIVE. A reclassifying refutation makes it LEGITIMATE_DIFFERENCE. An incomplete comparison is INCONCLUSIVE.
- Severity starts from the rule's base in `policy/severity.yaml`. Provenance C caps it at ADVISORY. A rule with no provenance is capped by its policy entry or the policy default.
- CRITICAL needs provenance A or B, enough agreeing reads, and no refutation. Otherwise it is MAJOR.
- Confidence is HIGH, MEDIUM or LOW from the anchor score, agreeing reads and refutation outcomes. It is not a probability (D-04).
- `Finding.confidence` (a float) was removed; see PLAN D-21.
- Each of the seven tests has a positive and a negative test in `tests/skeptic/`.
- A rule with no rule card gets internal provenance A in `pipeline/run.py` (PLAN D-20). Such a rule can therefore reach CRITICAL or MAJOR, because it checks the document against itself.
