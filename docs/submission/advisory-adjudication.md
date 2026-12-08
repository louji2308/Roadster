# Synthetic advisory adjudication — seed 0

The recorded run produced 66 findings, of which 65 were raised (`CONFLICT` or
`NON_COMPLIANT`): 46 advisory and 19 mapped. The one remaining finding is `INCONCLUSIVE`
and is not raised. This is a synthetic-only analysis;
it does not change the assurance scoreboard, its ground truth, or its scoring.
Measured 2026-12-08 at `ecb2570`: `uv run python tools/advisory_adjudication.py` reproduces the counts below.

## Method

The script `tools/advisory_adjudication.py` identifies raised findings, resolves
their claim IDs to source locations, and reads the rendered synthetic PDFs
through pipeline ingest and the isolated PDF extractor. It does not use the
finding's evidence values. It writes one object per raised finding to the
uncommitted `artifacts/assure/adjudication.json`. Row numbers are zero-based
extractor table coordinates. A duplicate names a second finding about the
same source discrepancy, not a second defect. `INCONCLUSIVE` is retained in
every denominator, not silently omitted.

The following source checks were applied to advisory findings:

| Rule | Source check and decisions |
| --- | --- |
| ARITH-DERIVED-LENGTH | Compare the report length with the schedule limits' difference; duplicate of D20-DERIVATION: 1. |
| CHAIN-NON-MONOTONIC | Order the identified source rows top-to-bottom; a valid report requires adjacent rows and a decrease. Invalid: 37. |
| CHAIN-OUTSIDE-LIMITS | Compare the rendered structure chainage with the schedule limits; duplicate of CHAINAGE-LIMITS: 1. |
| CONS-CHAINAGE-MISMATCH | Compare the two rendered chainage cells for the identified structure. Valid: 1. |
| CONS-COUNT-MISMATCH | Compare the rendered counts; duplicate of COUNT-MISMATCH: 1. |
| CONS-EDITION-MISMATCH | Compare the rendered edition citations; duplicate of EDITION-CITATION: 1. |
| PREC-AMBIGUOUS | Source values alone cannot establish precedence ambiguity. Inconclusive: 3. |

The mapped findings were not independently adjudicated: all 19 are
`INCONCLUSIVE`, not inferred from ground-truth anchors or treated as invalid.
Consequently the figures below are conservative **confirmed-valid fractions**,
not estimates of actual precision; unknown outcomes remain in the denominator.
Duplicates are not counted as distinct valid findings.

| Measure | Confirmed-valid / denominator | Value |
| --- | --- | --- |
| All raised, conservative adjudicated fraction | 1 / 65 | 1.54% |
| Mapped raised, conservative adjudicated fraction | 0 / 19 | 0.00% |
| Evaluation coverage, decided / raised | 42 / 65 | 64.62% |

Decision counts: VALID 1; INVALID 37; DUPLICATE 4; INCONCLUSIVE 23.
The existing, separately calculated scoreboard mapped precision remains
**16 / 19 = 84.21%**, based on its unchanged manifest-anchor scoring method.
It must not be substituted for the independently adjudicated fraction.

Verification commands: `uv run roadster run --seed 0`,
`uv run roadster assure --findings artifacts/e2e/findings.json`, and
`uv run python tools/advisory_adjudication.py`.
