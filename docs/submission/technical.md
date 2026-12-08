# Technical overview

## Architecture

Roadster separates extraction, validation and officer review. The synthetic end-to-end runner
reads a package manifest, inventories and checks document hashes, extracts claims, and writes a
SQLite ledger. It discovers validation engines, collects candidates, then passes them to the
Skeptic. Run artifacts, including findings, are written under `artifacts/e2e/`; intermediate
steps use content-based cache keys.

The FastAPI service exposes the officer-workbench API, and the React UI provides the local
review interface. A workspace can take an uploaded DPR zip, run the pipeline on it, and export
PDF and XLSX outputs. Locally, the seed-0 demo project shows the recorded run's findings when
`artifacts/e2e/findings.json` exists; otherwise it falls back to a synthetic mock set. The rules
list is always the mock set (`roadster/api/mock.py`). Separate assurance code produces scoreboard
and coverage outputs from its inputs.

## Validation logic

- Ingest records missing, unsupported or digest-mismatched documents rather than treating them
  as successfully read. The pipeline's tabular extraction path handles PDF and XLSX inputs.
- Claims retain source anchors; the ledger represents chainage and numeric values with decimal
  arithmetic. Validation engines emit candidates rather than directly deciding findings.
- The Skeptic runs refutation checks, assigns verdict and policy-based severity, and constructs
  evidence pairs, values, suggested actions and version stamps. Missing or insufficient evidence
  can produce an `INCONCLUSIVE` verdict. Calibration is not shipped; raw confidence is retained.
  The calibrator audit found NEEDS WORK: raw scores are all 0 or 1, calibrated ECE is
  degenerate, and labels depend on verdict. Calibration does not determine severity.
- Synthetic mode is labelled **SYNTHETIC**. Findings are machine-generated and require officer
  review; they are not approvals.

## Limits

This is a prototype, not a complete substitute for expert review. Extraction can abstain, and
not every document format supported by individual extractors is handled by the end-to-end
tabular path. Missing or unreadable material limits coverage. A successful pipeline invocation
does not guarantee that candidates or findings were produced. Registry and provision availability
also limit what can be resolved. The synthetic mock API and pipeline are separate, so the demo
interface is not evidence that pipeline output has been reviewed or validated on real projects.

On synthetic seed-0 (measured 2026-12-08 at `ecb2570`), recall was 14 of 23 expected
defects (60.87%); automated scorer precision was 16 of 19 mapped raised findings (84.21%),
using page-level anchors. Source-validated precision was 1 of 65 raised findings (1.54%);
evaluation coverage was 42 of 65 (64.62%). Inconclusive findings remain in its precision
denominator. These measures use different methods; see [`precision.md`](precision.md). H05 was
not silent: an `EDITION-CITATION` finding shares its anchor. D05, D08, D09, D12, D16, D17 and D19
were not detected. D16 has no rule; D17 and D19 have engines that receive no matching claims on
seed 0 (see [`undetected-families.md`](undetected-families.md)).

Real-document benchmarking has not yet run and awaits the human's written waiver.
Only the human produces sample outputs on the human's machine, using `make sample-run`,
`make sample-summary` and `make sample-export`; outputs are not committed.

## Production path

Before deployment, integrate pipeline results with the review API, validate extraction and rules
against appropriately authorised material with domain experts, and measure accuracy and coverage
on recorded runs. Harden document isolation, operational security and deployment controls;
maintain source and edition provenance; and retain an officer decision step. These are future
work, not claims of current production readiness.

Prototype; confers no right or preference in any NHAI procurement.
