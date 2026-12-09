# Module: roadster/metrics

## Purpose

Statistics that come only from recorded officer review actions and from the run's own coverage records. Nothing here uses seeded data or a labelled set. These are the figures the accuracy page reports (D-05).

## Main entry points

- `run_precision`, `Precision`, `precision_label` (`precision.py`): officer-verified precision for one run.
- `wilson_interval` (`wilson.py`): Wilson score interval for a proportion.
- `coverage_certificate`, `rule_reviewed` (`certificate.py`): per-rule coverage rows, with reviewed counts.
- `decide`, `BreakerDecision` (`breaker.py`): circuit breaker that demotes a rule to ADVISORY on repeated not-useful reviews.
- `recall_statement` (`recall.py`): the recall line printed for a run.

## Inputs

- Review statuses recorded per finding (OPEN, CONFIRMED, NOT_USEFUL, RESOLVED, FOLLOW_UP).
- The run's coverage records.
- Tier budgets and the minimum review count from `policy/severity.yaml`.
- For recall: only whether a labels folder exists under the private folder (`recall.py`).

## Outputs

- Precision as confirmed divided by (confirmed plus not useful) with a Wilson 95% interval, or the words "none yet" when no review counts.
- A coverage certificate: per rule, eligible, checked, unassessed and reviewed, plus the unreadable pages named.
- A breaker decision: demote or keep, with the reason.
- Recall: "not measured" unless a labels file exists.

## Rules and limits

- Only CONFIRMED and NOT_USEFUL enter the precision denominator. OPEN, RESOLVED and FOLLOW_UP do not.
- The breaker counts the same two statuses. A rule with no budget for its tier is never demoted. Demotion needs the minimum number of counted reviews and a rate strictly above its budget.
- A demotion stays until an officer restores the rule (`POST /api/rules/{rule_id}/restore`).
- The recall check reads the labels folder's existence only; it never opens the file.
- Policy budgets are inference defaults in `policy/severity.yaml`, not measured accuracy.
