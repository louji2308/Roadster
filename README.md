# Roadster

**A local workbench that helps a highway officer review a Detailed Project Report (DPR).**

Prototype. It confers no right or preference in any NHAI procurement.

Roadster reads a DPR package, checks the values inside and across its documents, and shows each possible discrepancy with its source. It does not approve, reject or certify anything. It shows the evidence, and the officer decides.

---

## What it does

1. **Reads the package.** The officer uploads a zip or a folder of DPR documents: PDF, XLSX, XLS, CSV, ODS, DOCX, PPTX and KMZ. Each value is stored with its source anchor: the document, the page, and the box or cell it came from. Anything that cannot be read is recorded as unreadable, with the reason, never skipped.
2. **Compares values.** Deterministic engines check arithmetic and rounding (Decimal, ROUND_HALF_UP to two places), chainage order and limits, counts and attributes across documents, numerals against words, project identity, revisions, and standards citations.
3. **Challenges each candidate.** A refutation step, the Skeptic, runs seven tests (basis, revision, definition, read, provision, subtotal, rounding). A candidate that does not survive is dropped with its reason. Nothing reaches the officer unchallenged.
4. **Sets severity from a policy file, not from a model.** Severity comes from `policy/severity.yaml`, keyed on rule IDs. CRITICAL or MAJOR needs a governing source of provenance A or B and survival of every applicable refutation test; otherwise the finding is MINOR or ADVISORY.
5. **Shows evidence first.** The officer sees the two source locations side by side, the extracted values, the calculation, the governing source (or why it is not determined), and a suggested action. The officer can confirm a finding, mark it for follow-up, mark it not useful (with a reason), or resolve it. Reviews are saved with the officer's name and the time.
6. **Records what it did not check.** Coverage lists unread pages, unassessed items and abstentions, each with its reason.
7. **Exports.** A PDF letter and an XLSX workbook, both marked **MACHINE-GENERATED — FOR OFFICER REVIEW**, with the same finding IDs as the workbench.

## What it deliberately does not do

- **No model decides.** No AI model runs at runtime. No model sets compliance, arithmetic, severity or precedence.
- **No cloud.** Processing is local. No hosted OCR, no hosted LLM, no AWS. Engines and extractors run in a child process whose sockets are guarded (`roadster/extract/isolation.py`).
- **No probability.** Confidence is a categorical level, HIGH, MEDIUM or LOW, computed from measured anchor quality, read agreement and refutation outcomes (`roadster/skeptic/verdict.py`).
- **No invented data.** The product ships no sample, demo project or seeded finding. Results come only from a package the user uploads. Test inputs are built in code and are never shown as results.
- **No guessed bid date.** The officer supplies it with `roadster run --bid-date YYYY-MM-DD`. Without it, bid-dependent checks abstain and say so.

## Status

Every figure below is a measured or counted value. Items not yet measured are listed as such.

| Item | Current state |
|---|---|
| Automated tests | 1,115 passed in the full pytest run on 14 Dec 2026 |
| API contract | 2.6.0 (`contracts/VERSION`) |
| Rule cards | 4 in the registry: 1 ADVISORY_ONLY, 3 DISABLED. None is ACTIVE. |
| Real-world precision | Not measured. Precision comes only from recorded officer reviews. |
| Real-world recall | Not measured. No independently labelled set exists. |
| Scanned-document OCR accuracy | Not measured. |
| Memory consumption | Not measured. |
| Docker end-to-end run | Not verified. The compose file exists; its image build has not been run. |

Performance figures are recorded in `TODO.md` under P11, with outputs checked against stored hashes. A 1,500-page package takes about seven minutes (P11-12).

## Quick start (Windows PowerShell)

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js and pnpm.

```powershell
# 1. Install, once, from the repository root
uv sync --python 3.12
cd ui
pnpm install
cd ..

# 2. Start the API (first window)
uv run roadster serve          # http://127.0.0.1:8000

# 3. Start the workbench (second window)
cd ui
pnpm dev                       # http://localhost:5173
```

Open http://localhost:5173, upload a zip of the DPR package on the intake screen, confirm the type of each file, and start the run.

On a POSIX shell, `make bootstrap` runs step 1 and `make dev` starts steps 2 and 3 together.

## Run without the browser

```powershell
uv run roadster run --package "<folder-of-DPR-documents>" --project <CODE> --workspace "<folder-outside-the-repository>"
```

Keep `--workspace` outside the repository. The command prints the run counts and the workspace path. Add `--bid-date YYYY-MM-DD` when the officer knows the bid date.

## Verify

```powershell
make verify-fast
```

This runs lint, type checks, the unit tests, the contract check, the confidentiality check and the licence check. The individual checks are also available directly:

- `uv run pytest -q -o addopts=''` for the test suite
- `uv run python tools/contract_check.py` for the API contract
- `uv run python tools/check_confidentiality.py` for the confidentiality rules
- `uv run python tools/licence_check.py` for the dependency licence record

## Data handling

Sample documents never enter the repository. Keep any sample in a folder outside it, for example `~/roadster-private/`. The path guard in `roadster/privacy.py` refuses paths under that folder and inside a `Demo` folder. Derived outputs go to git-ignored locations. The full rules are in [docs/DATA-HANDLING.md](docs/DATA-HANDLING.md).

## Repository layout

| Path | Contents |
|---|---|
| `roadster/` | Python package: ingest, extraction, page map, ledger, engines, Skeptic, workspace, API, exports |
| `ui/` | React 18 and TypeScript workbench, built with Vite and Tailwind v4 |
| `contracts/` | API contract (`VERSION`, `openapi.yaml`, models) and the generated client |
| `registry/` | Provisions, rule cards and extraction patterns, each with its source |
| `policy/` | Severity policy keyed on rule IDs |
| `tests/` | Unit, engine, export, API and known-answer tests, with inputs built in code |
| `tools/` | Checks and utilities: contract, confidentiality, licence, design lint, status |
| `docs/` | Project documents, one per topic |
| `PLAN.md`, `TODO.md`, `AGENTS.md` | The plan, the tracker with evidence lines, and the working rules |

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): components and data flow, as built.
- [docs/VALIDATION.md](docs/VALIDATION.md): rules, provenance, severity caps and refutation tests.
- [docs/ACCURACY.md](docs/ACCURACY.md): what is measured, how, and what is not.
- [docs/LIMITATIONS.md](docs/LIMITATIONS.md): what the prototype cannot do yet, and why.
- [docs/CONCEPT-NOTE.md](docs/CONCEPT-NOTE.md): problem, method, technology and intended use.
- [docs/DATA-HANDLING.md](docs/DATA-HANDLING.md): how sample and public documents are handled.
- [docs/NOTICE-MAP.md](docs/NOTICE-MAP.md): where each deliverable in the hackathon notice is answered.
- [docs/STATUS.md](docs/STATUS.md): counts from the latest run record.
- [docs/modules/](docs/modules/): one page per package in `roadster/`.

## Limitations

- Recall is not measured, so the prototype cannot say how many real issues it misses.
- Precision is known only for runs where officers have recorded reviews.
- Scanned pages are read by OCR, which is slow (about 20 seconds per page per engine) and not yet measured for accuracy.
- Borderless tables are read through an inferred grid and are marked as such; findings on them read at most LOW.
- Standards rule cards are mostly disabled or advisory until their primary sources are recorded.
- The workbench is laid out for a fixed desktop width and scales down on narrow screens.

Full list: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

---

Prototype; confers no right or preference in any NHAI procurement.