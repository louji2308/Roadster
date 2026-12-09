# Module: roadster/coverage.py

## Purpose

The coverage certificate for one run: what extraction could and could not read, per rule and per document. It is the honest statement of what was checked. It is used by the workspace view (`roadster/workspace/view.py`).

## Main entry points

- `build_coverage(...)`: the per-rule and per-document rows for a run.
- `coverage_records`, `rule_coverage_records`: the record builders.
- `default_specs`, `RuleSpec`, `RuleInput`: the table that says which claims each rule reads.
- Constants `CODE_LIMIT`, `RULE_INPUTS` are used by the tests.

## Inputs

- The extraction record file written by the pipeline: `{"records": [{doc_id, unit, ref, status, claims, reason}]}`, one record per page, sheet or document.
- The run's claims and which engines ran.

## Outputs

- Per rule: eligible, checked, unassessed (with a reason) and the unreadable pages of the documents it depends on.
- Per document: its units and how each was read.

## Rules and limits

- A rule depends on a document only when the document carries a claim the rule's engine reads (`RuleSpec`).
- A rule's checked count is set only when its engine ran in the run. Everything else is unassessed, with the reason.
- An abstained page of a dependent document is named as unreadable.
- A page that carries no claim of a rule is not attributed to that rule. It stays visible in the document records.
- Coverage counts pages, sheets and documents. It does not count values.
- Tests: `tests/metrics/test_coverage_certificate.py`, `tests/metrics/test_coverage_per_rule.py`.
