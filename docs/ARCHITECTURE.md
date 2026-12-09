# Roadster: architecture as built

Prototype; confers no right or preference in any NHAI procurement.

This file describes the code in the repository on 9 Dec 2026. Every finding and export that Roadster produces is marked MACHINE-GENERATED — FOR OFFICER REVIEW. AWS is not used.

File name: this file is `ARCHITECTURE.md` because `docs/Architecture.md` (an owner file) already exists, and Windows file names are case-insensitive. Rename it to `ARCHITECTURE.md` once the owner file is archived (PLAN D-12).

## 1. Overview

The whole product runs on the officer's machine. Nothing is sent out.

```
Officer's browser
  React workbench (ui/)                  Vite, TypeScript, Tailwind v4
    FastAPI app on 127.0.0.1             roadster/api/app.py
      Store (JSON files)                 roadster/api/store.py
      Workspace                          roadster/workspace/
        Pipeline                         roadster/pipeline/run.py
          ingest > extract > ledger > engines > skeptic > findings
      Exports                            roadster/export/ (PDF letter, XLSX workbook)
Registry (registry/)    Policy (policy/severity.yaml)    Contracts (contracts/)
```

`roadster serve` starts the API on 127.0.0.1:8000 by default (roadster/cli.py). CORS allows only localhost and 127.0.0.1 origins (roadster/api/app.py).

## 2. Workbench (ui/)

- Stack (ui/package.json): React 18.3.1, react-router-dom 7, Vite 7, TypeScript 5.9, Tailwind CSS 4. Playwright is the end-to-end test tool.
- The API client is in `ui/src/api/` (client.ts, types.ts, workspace.ts).
- The screens are being bound to the real API. PLAN §2.2 records template copy and extra routes as open problems (P-16, P-17). This document does not verify whether they are removed.

## 3. API (roadster/api/app.py)

- Projects: GET and POST `/api/projects`; GET `/api/meta`.
- Package: POST `/api/projects/{id}/package` (upload); GET `.../package`; PUT `.../package/files/{path}/type` (the officer confirms a file's document type).
- Runs: POST `/api/projects/{id}/run` and POST `.../import` (a local folder), both return a job (202); GET `/api/jobs/{id}`.
- Review: GET `/api/projects/{id}/findings`; GET `/api/findings/{id}`; POST `/api/findings/{id}/review`.
- Evidence: GET `/api/evidence/{claim_id}/crop` and `/cells`.
- Assurance: GET `/api/projects/{id}/coverage`, `/chainage-spine`, `/unmapped-headers` (and POST `/map`); GET `/api/assurance/scoreboard`; GET `/api/rules`; POST `/api/rules/{id}/restore`.
- Export: GET `/api/projects/{id}/export?kind=letter` or `kind=workbook`.

Deployed mode (`ROADSTER_DEPLOY=1`) is read-only. Uploads, imports and runs are refused, state goes to a temporary directory, and only REAL mode is allowed (roadster/api/deploy.py).

## 4. Workspace store

Workspaces are stored as JSON files. No SQLite database holds them (roadster/api/store.py, roadster/workspace/packages.py).

```
<data dir>                      default .private/api-data inside the repo (gitignored);
                                ROADSTER_DATA_DIR overrides it
  projects.json                 list of projects; ids match ^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$
  reviews.json                  officer review per finding id
  rule-state.json               rule status overrides (ACTIVE, ADVISORY_ONLY, DISABLED)
  workspaces/<project id>/
    package/                    staged files of the uploaded package
    package-manifest.json       inventory: path, size, SHA-256, status, document type
    package-types.json          document types the officer confirmed
    header-map.json             header mappings the officer confirmed
    run/                        last run: view.json, status.json, pipeline output
```

- Each JSON write goes to a temporary file, which then replaces the target (`_atomic_write` in store.py).
- Installing a new package deletes the previous run and the confirmed types (`install` in packages.py).
- SQLite appears only in the per-run ledger, `ledger.sqlite`, written by each pipeline run (SQLAlchemy 2, WAL; roadster/ledger/db.py).

## 5. Pipeline (roadster/pipeline/run.py)

Each step writes one artifact in the run folder. A step is skipped when its input key has not changed (roadster/pipeline/cache.py).

| Step | What it does | Main code |
|---|---|---|
| ingest | Lists every file, computes SHA-256, marks readable or not, sets the document type from the filename, the package's own manifest (see §10) or the type the officer confirmed. Writes `ingest.json`. | roadster/workspace/classify.py, packages.py, roadster/ingest/ |
| extract | Reads PDF text layers (pdfplumber; pypdfium2 renders crops), XLSX (openpyxl), KMZ placemarks and PPTX slide text. Each value keeps its source anchor. Writes `claims.json`. | roadster/extract/, roadster/engines/*/claims.py |
| ledger | Writes the claims into `ledger.sqlite`. The schema has twelve tables. | roadster/ledger/ |
| engines | Runs every registered engine. Engines emit candidates only and never set severity. | roadster/engines/ |
| skeptic | Runs the refutation tests, assigns verdict, confidence level and severity, and writes `findings.json`. | roadster/skeptic/ |

- File extraction runs in a child process (roadster/extract/isolation.py uses `subprocess.run`). The child process blocks socket use (roadster/extract/worker.py).
- Engines are discovered automatically (`discover_engines` in roadster/pipeline/engines.py). Each engine registers the rule ids it emits (`register_engine`).

## 6. Registry, policy and contracts

- `registry/rulecards/*.yaml`: four rule cards. `registry/provisions/*.yaml`: two shoulder-width provisions. `registry/precedence.yaml`: the contract precedence ladder. `registry/patterns.yaml`: label patterns compiled by roadster/match/patterns.py. `registry/sources.md`: the source record.
- All four cards and both provisions are provenance C (registry/sources.md). DISABLED cards are not evaluated (roadster/registry/loader.py, roadster/engines/compliance/engine.py).
- `policy/severity.yaml`: base severity and the cap without provenance A or B, per rule id. Loaded by roadster/skeptic/policy.py. Engines do not read it.
- `contracts/models.py` holds the Pydantic models (Verdict, Severity, Provenance, RefutationTest and others). `contracts/protocols.py` holds the engine interface.

## 7. Exports and evidence

- `roadster/export/pdf.py` builds the letter (reportlab, A4). `roadster/export/xlsx.py` builds the workbook (openpyxl). Each export line carries the machine marking (`MACHINE_LINE` in roadster/export/model.py). The project code keys the export.
- `roadster/render/evidence.py` and `roadster/workspace/crop.py` cut page crops with pypdfium2. Cell values come from `roadster/api/cells.py`.
- PLAN §2.2 (P-15) records that evidence cells are empty for workspaces. This document does not re-check it.

## 8. Network and processing

- The Python code in `roadster/` and `contracts/` makes no HTTP call. Searching for `urllib`, `requests`, `httpx` and `socket` finds no call in those folders, except the socket guard in `roadster/extract/worker.py`, which refuses sockets in the parser process.
- `tools/fetch_public.py` (urllib) is a script that downloads public documents. It is not part of the pipeline.
- No model SDK is imported in `roadster/` or `contracts/`. The ML package was removed in commit `0cc345f`. No hosted OCR, LLM, vector or GPU service is used.

## 9. Docker (present, build not verified)

- `docker/compose.yaml` defines one service, `api`, bound to 127.0.0.1:8000, with a read-only filesystem and `ROADSTER_MODE=REAL`.
- `docker/Dockerfile` (python:3.12-slim) sets `ROADSTER_MODE=SYNTHETIC` as the image default. Compose overrides it to REAL. The image default should be changed to REAL.
- The image build and `docker compose config` are not verified in this document. Decision D-19 keeps Docker; verification is item P7-03.

## 10. Open items

- The package's own `manifest.json` can still set document type, document id and revision (`_declared_documents` in roadster/workspace/packages.py). Decision D-08 says it cannot. Open.
- The Dockerfile image default (above). Open until P7-03.
- Further limits are in `docs/LIMITATIONS.md`.
