# Technical overview

## Architecture

Roadster separates extraction, validation and officer review. The synthetic end-to-end runner
reads a package manifest, inventories and checks document hashes, extracts claims, and writes a
SQLite ledger. It discovers validation engines, collects candidates, then passes them to the
Skeptic. Run artifacts, including findings, are written under `artifacts/e2e/`; intermediate
steps use content-based cache keys.

The FastAPI service exposes the officer-workbench API, and the React UI provides the local
review interface. The current API uses a synthetic mock repository: the synthetic pipeline's
generated findings are not automatically the workbench's data source. Separate assurance code
produces scoreboard and coverage outputs from its inputs.

## Validation logic

- Ingest records missing, unsupported or digest-mismatched documents rather than treating them
  as successfully read. The pipeline's tabular extraction path handles PDF and XLSX inputs.
- Claims retain source anchors; the ledger represents chainage and numeric values with decimal
  arithmetic. Validation engines emit candidates rather than directly deciding findings.
- The Skeptic runs refutation checks, assigns verdict and policy-based severity, and constructs
  evidence pairs, values, suggested actions and version stamps. Missing or insufficient evidence
  can produce an `INCONCLUSIVE` verdict. Confidence calibration is separate from severity.
- Synthetic mode is labelled **SYNTHETIC**. Findings are machine-generated and require officer
  review; they are not approvals.

## Limits

This is a prototype, not a complete substitute for expert review. Extraction can abstain, and
not every document format supported by individual extractors is handled by the end-to-end
tabular path. Missing or unreadable material limits coverage. A successful pipeline invocation
does not guarantee that candidates or findings were produced. Registry and provision availability
also limit what can be resolved. The synthetic mock API and pipeline are separate, so the demo
interface is not evidence that pipeline output has been reviewed or validated on real projects.

## Production path

Before deployment, integrate pipeline results with the review API, validate extraction and rules
against appropriately authorised material with domain experts, and measure accuracy and coverage
on recorded runs. Harden document isolation, operational security and deployment controls;
maintain source and edition provenance; and retain an officer decision step. These are future
work, not claims of current production readiness.

Prototype; confers no right or preference in any NHAI procurement.
