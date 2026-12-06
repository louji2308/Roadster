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
currently uses a synthetic mock repository, not the pipeline's generated findings.
Alternatively, `make demo` starts the API and prints its mode and contract version.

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

## Data and review

Strict Mode S: agents never read the sample. The human runs sample commands locally; sample
material and sample-derived outputs must remain outside Git and must not be sent to hosted
services. Synthetic results carry the **SYNTHETIC** watermark and must not be mixed with real
results. Machine-generated findings are for officer review.

Prototype; confers no right or preference in any NHAI procurement.
