# API module (P1/L1D, workspace run P-ws)

**Purpose:** Officer-review API surface implementing the C3 contract (`contracts/openapi.yaml`, version 1.1.0).

**Inputs:**
- The synthetic demo repository (`roadster.api.mock`), labelled SYNTHETIC. It keeps its recorded run.
- Per workspace, under the data directory: its uploaded package (`package/`), its manifest and its
  run (`run/`). Nothing from one workspace is read for another.

**Workspace flow (real):**
- `POST /api/projects/{id}/package`: a zip, multipart. Safe extraction refuses absolute paths, `..`,
  device names, symbolic links, encrypted entries, duplicates, too many entries, too large unpacked size and
  an implausible compression ratio (`roadster/workspace/safety.py`). Each refusal is a 422 with its code.
  Replacing a package clears the run.
- `POST /api/projects/{id}/import`: a local folder (local mode only) or a synthetic seed, copied into the package.
  Refused with 403 `DEPLOY_READ_ONLY` when `ROADSTER_DEPLOY=1`.
- `POST /api/projects/{id}/run`: runs the real pipeline on the workspace package (`roadster/workspace/run.py`).
  The job reports the pipeline step it is in, or FAILED with a code and reason. Findings, coverage, spine and
  unmapped headers come from that run only. `run/documents.json` records the package file behind each cited document.

**Evidence crops (real):** `GET /api/evidence/{claim_id}/crop` renders the cited PDF page region with pypdfium2
at 150 dpi, outlined in red, and caches the PNG under the run's `crops/` folder. A region that cannot be
rendered is a 422 with its code and reason (`NOT_A_PAGE`, `DOCUMENT_MISSING`, `PAGE_NOT_IN_DOCUMENT`,
`BBOX_OUTSIDE_PAGE`, `PDF_UNREADABLE`). The demo's cited pages are not in its synthetic seed package, so demo
crops are refused with `PAGE_NOT_IN_DOCUMENT` (or `NOT_A_PAGE` for workbook cells). Nothing is substituted.

**Exports (real):** `GET /api/projects/{id}/export?kind=letter` returns a PDF (reportlab). `kind=workbook` returns
an XLSX (openpyxl) with a Findings sheet (evidence references and review status) and a Coverage sheet. Both are
built from the workspace's findings and carry "MACHINE-GENERATED — FOR OFFICER REVIEW". Synthetic exports say SYNTHETIC.

**Other endpoints:**
- `GET /api/meta`, `GET /api/projects`, `POST /api/projects`, `GET /api/jobs/{id}`
- `GET /api/projects/{id}/findings`, `GET /api/findings/{id}`, `POST /api/findings/{id}/review`
- `GET /api/evidence/{claim_id}/cells`: workbook cell neighbourhood (demo only; workspaces return no cells yet)
- `GET /api/projects/{id}/coverage`, `GET /api/projects/{id}/chainage-spine`
- `GET /api/projects/{id}/unmapped-headers` and `POST .../map`
- `GET /api/assurance/scoreboard` (accuracy is null until a recorded run is scored)
- `GET /api/rules`, `POST /api/rules/{id}/restore`. The rule list comes from the mock repository (`roadster/api/mock.py`), not from `registry/rulecards/`.

**Deployed mode** (`ROADSTER_DEPLOY=1`): package upload, import and run return 403 `DEPLOY_READ_ONLY`. Reviews are written under `/tmp`.

**Not built (said plainly by the API):**
- Re-running the demo: `POST /api/projects/SYN-PROJECT-01/run` and `.../import` answer FAILED with
  `DEMO_RUN_NOT_BUILT` / `DEMO_IMPORT_NOT_BUILT`.
- Workbook cell neighbourhoods for workspace claims: `/cells` returns an empty list for them.
- Accuracy for workspace runs: unscored, no reference answers exist for a package.
- Crops for the demo: its cited pages do not exist in the synthetic seed package, so they are refused.

**Validation:** every response validates against `contracts/openapi.yaml` via Pydantic models.
Tests: `tests/api/test_workspace_run.py` (real run on two synthetic packages, crops, exports),
`tests/workspace/test_crops.py`, `tests/export/test_exports.py`, `tests/api/test_workspace_package.py`.

**Notes:**
- Every response carries `X-Roadster-Mode`; the UI watermarks SYNTHETIC results.
- Review state persists under the data directory across API restarts.
- The TypeScript client is generated from the OpenAPI document (`uv run python -m roadster.api.generate_client`).
