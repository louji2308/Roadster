# Roadster

Prototype; confers no right or preference in any NHAI procurement.

Roadster is a local workbench that helps an officer review a highway Detailed Project Report (DPR). The officer uploads a DPR package as a zip or a folder. The system reads the PDF, XLSX, KMZ and PPTX files it can read, keeps each value with its source anchor (document, page, box or cell), and runs deterministic engines that compare values inside and across documents. A separate refutation step (the Skeptic) challenges each candidate finding, and severity comes from a policy file. The officer sees the evidence first, records a review action for each finding, and exports a PDF letter and an XLSX workbook. Every finding and export is marked MACHINE-GENERATED — FOR OFFICER REVIEW.

## What Roadster does not do

Roadster does not approve, reject or certify a DPR, and it does not take any decision on an officer's behalf. No AI model runs at runtime: no model sets compliance, arithmetic, severity or precedence, and confidence is a categorical level (HIGH, MEDIUM or LOW), not a probability. Documents are processed on the local machine, in a child process whose sockets are guarded (`roadster/extract/isolation.py`). No hosted OCR or hosted LLM is used; AWS is not used. OCR is not performed; values come from text layers only. Recall is not measured. Precision is reported only from officer review actions recorded on a run. The product ships no sample, demo project or seeded findings: results come only from a package the user uploads.

## Quick start from a fresh clone

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js, pnpm and GNU make.

1. Install (once, from the repository root):

   ```sh
   make bootstrap
   cd ui
   pnpm install
   cd ..
   ```

   `make bootstrap` runs `uv sync --python 3.12`.

2. Start the API (terminal 1, from the repository root):

   ```sh
   uv run roadster serve
   ```

   The API listens on http://127.0.0.1:8000.

3. Start the workbench (terminal 2):

   ```sh
   cd ui
   pnpm dev
   ```

   Open http://localhost:5173.

On a POSIX shell, `make dev` starts steps 2 and 3 together. It writes its logs to `.private/logs/`, so on Windows run steps 2 and 3 in two terminals.

In the workbench, upload a zip of the DPR package on the intake screen, confirm the type of each file, and start the run. Progress is reported by the run job.

## Run a pipeline on a folder (no browser)

```sh
uv run roadster run --package <folder-of-dpr-documents> --project <CODE> --workspace <folder-outside-the-repo>
```

`--package` is a folder that holds the DPR documents. `--project` is the project code that labels the workspace. `--workspace` is the folder that holds the workspaces. Pass a folder outside the repository: the default (`.private/cli-workspaces` inside the repository) is git-ignored but is still inside the repository tree. The command prints the run counts and the workspace path.

## Data handling

The sample never goes in the repository. The sample lives in a folder outside the repository (`~/roadster-private/` by default, or the path in `ROADSTER_PRIVATE`). The path guard in `roadster/privacy.py` refuses any path under that folder and any path inside a `Demo` folder. Sample output folders such as `submission/private-outputs/` are git-ignored. Agents do not open sample content. The full rules are in [docs/DATA-HANDLING.md](docs/DATA-HANDLING.md).

## Verify

```sh
make verify-fast
```

This runs lint, type checks, the unit tests, the contract check, the confidentiality check and the licence check.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): components and data flow.
- [docs/VALIDATION.md](docs/VALIDATION.md): rules, provenance, severity caps and refutation tests.
- [docs/LIMITATIONS.md](docs/LIMITATIONS.md): what the prototype cannot do yet and why.
- [docs/ACCURACY.md](docs/ACCURACY.md): what is measured, how, and what is not measured.
- [docs/CONCEPT-NOTE.md](docs/CONCEPT-NOTE.md): problem, method, technology and intended use.
- [docs/NOTICE-MAP.md](docs/NOTICE-MAP.md): where each deliverable in the Notice is answered.
- [docs/STATUS.md](docs/STATUS.md): measured results from the latest run record.
- [docs/DATA-HANDLING.md](docs/DATA-HANDLING.md): how the sample and public documents are handled.
- [docs/modules/](docs/modules/): one page per package in `roadster/`.

## Layout

- `roadster/`: Python package (ingest, extraction, ledger, engines, Skeptic, workspace, API, exports).
- `ui/`: React workbench.
- `contracts/`: API and data contracts.
- `registry/`: provisions, rule cards and extraction patterns, with sources.
- `policy/`: severity policy keyed on rule IDs.
- `tests/`: unit and known-answer tests, with inputs built in code.
- `docs/`: project documents.

Prototype; confers no right or preference in any NHAI procurement.
