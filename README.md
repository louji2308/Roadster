# Roadster

Roadster is a local-first prototype for evidence-backed validation of highway Detailed Project
Reports. It extracts source-anchored claims, compares them using deterministic validation
engines, and challenges candidate findings before presenting them for officer review. It assists
reviewers; it does not approve documents or take decisions on their behalf.

## Synthetic demo

Install Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js, pnpm and GNU make. From the
repository root, bootstrap once, then run the synthetic end-to-end check and start the workbench:

```sh
make bootstrap
cd ui && pnpm install && cd ..
make e2e
make dev
```

Open http://localhost:5173. The API is at http://127.0.0.1:8000. `make e2e` checks and runs
the seed-0 synthetic package; its artifacts are written to `artifacts/e2e/`. The workbench API
shows the pipeline's findings only when `artifacts/e2e/findings.json` exists locally (after
`make e2e`); otherwise it falls back to a synthetic mock set. The deployed demo never uses the pipeline.
Alternatively, `make demo` starts the API and prints its mode and contract version.

## Benchmarks

Two benchmarks are used. They are reported separately and never mixed.

**1. Synthetic benchmark (published here).** Generated seed-0 package with 23 injected defects and 7 hard negatives, labelled `SYNTHETIC`. Measured on `main` at `ecb2570` on 2026-12-08; all figures and commands are in `docs/CURRENT-STATE.md`:
- Recall: 14 of 23 expected defects detected (60.87%).
- Automated scorer precision: 16 of 19 mapped raised findings (84.21%). This uses a page-level anchor match and is an upper bound.
- Source-validated precision: 1 of 65 raised findings confirmed against the source values (1.54%); 42 of 65 raised findings decided (64.62% coverage). Detail in `docs/submission/precision.md`.
- Raised findings: 65 (`CONFLICT`) of 66 total; 46 advisory findings have no defect family and are not scored.
- Known failure: hard negative H05 is not silent (one edition-citation finding shares its anchor). Kept as a documented failure.

**2. Public real-document benchmark (method published here, results not).** The official sample material supplied for the Hackathon is used only under the human-authored waiver `DP-06-WAIVER` in `orchestration/decisions.md`. Its files are never committed. Its results are sample-derived, so they are reported only in the portal submission. The method is in `docs/submission/public-benchmark.md`: an inventory of documents, a ground truth verified against source values, a manifest-free pipeline run, and both scorer and source-validated precision.

## Layout

- `roadster/` — ingestion, extraction, ledger, validation, API and assurance code.
- `ui/` — React officer workbench.
- `tests/` — automated tests.
- `registry/` — provision and source registry data.
- `fixtures/synthetic/` — synthetic demo fixtures.
- `docs/` — module and [submission documentation](docs/submission/README.md).

## Verification

```sh
make verify-fast
make verify-lane LANE=<id> PHASE=<n>
```

The lane check also checks changed-file scope against the selected phase plan.

## Status

Current measured state, with commands and dates: [`docs/CURRENT-STATE.md`](docs/CURRENT-STATE.md).

Synthetic seed-0 recall is 14 of 23 expected defects (60.87%). Automated scorer
precision is 16 of 19 mapped raised findings (84.21%), using a limited page-level
anchor method. Source-validated precision is 1 of 65 raised findings (1.54%),
with 42 of 65 evaluated (64.62%); inconclusive findings remain in the denominator.
See [precision](docs/submission/precision.md) for the methods and breakdown.
H05 is not silent: an `EDITION-CITATION` finding shares its anchor. D05,
D08, D09, D12, D16, D17 and D19 were not detected (see
[undetected families](docs/submission/undetected-families.md)). Calibration is
not shipped; raw confidence is retained. The calibrator audit found NEEDS WORK
because raw scores are all 0 or 1, calibrated ECE is degenerate, and labels depend
on verdict. Upload of a DPR zip, the pipeline run on that workspace, PDF and XLSX
exports, and PDF evidence crops are on `main`. Real-document benchmarking is
pending the human's written waiver. Only the human produces sample outputs on the
human's machine with `make sample-run`, `make sample-summary` and
`make sample-export`; outputs are not committed.
The submission deadline is Mon 14 Dec 2026, 11:00 IST, per the owner's direction.

## Data and review

Strict Mode S: agents never read the sample. The human runs sample commands locally; sample
material and sample-derived outputs must remain outside Git and must not be sent to hosted
services. Synthetic results carry the **SYNTHETIC** watermark and must not be mixed with real
results. Machine-generated findings are for officer review.

Prototype; confers no right or preference in any NHAI procurement.
