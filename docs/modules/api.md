# Module: roadster/api

## Purpose

The local HTTP API that the workbench calls. FastAPI application `roadster.api.app:app`, served by `roadster serve` (uvicorn, default host 127.0.0.1). It serves only what the pipeline produced from a package the user uploaded.

## Main entry points

- `create_app` (`app.py`): builds the application; `app` is the served object.
- Routes (`app.py`): `GET /api/meta`; `GET|POST /api/projects`; `POST|GET /api/projects/{id}/package`; `PUT .../package/files/{path}/type` (officer confirms a file type); `POST /api/projects/{id}/import` (local folder import, path checked by `roadster.privacy.guard_path`); `POST /api/projects/{id}/run`; `GET /api/jobs/{id}`; `GET /api/projects/{id}/findings`; `GET /api/findings/{id}`; `POST /api/findings/{id}/review`; `GET /api/evidence/{claim_id}/crop`; `GET /api/evidence/{claim_id}/cells`; `GET /api/projects/{id}/coverage`; `.../chainage-spine`; `.../unmapped-headers` (and `/map`); `GET /api/rules`; `POST /api/rules/{rule_id}/restore`; `GET /api/projects/{id}/export`; `GET /api/assurance/scoreboard`.
- `Store` and `WorkspaceState` (`store.py`): workspaces and their runs under `workspaces/<id>/`; rule cards from the registry on disk; review state and header mappings as JSON files.
- `JobRegistry`, `Job` (`jobs.py`): background workspace jobs.
- `blocked` (`gate.py`): answers a read only from a finished run.
- `check_deployed_config`, `is_deployed` (`deploy.py`): read-only deployment guard.
- `neighbourhood` (`cells.py`): workbook cells around an anchored cell, read without evaluating formulas.
- `payload_of`, `json_response`, `error_response` (`responses.py`).
- `generate_client.py`: writes `ui/src/api/types.ts` from `contracts/openapi.yaml`; `--check` fails when stale.

## Inputs

- HTTP requests. Uploads are zip files, size-limited (see `roadster/workspace/limits.py`).
- Local folder paths for `import`, refused when they fall under the private folder or a `Demo` folder.
- Review actions: CONFIRMED, NOT_USEFUL (a reason is required), RESOLVED, FOLLOW_UP.

## Outputs

- JSON responses, with Decimal values as exact strings.
- Evidence crops (PNG) and workbook cells for a claim's anchor.
- Export of a run as PDF letter and XLSX workbook.

## Rules and limits

- `current_mode()` always returns REAL.
- Deployed mode (`ROADSTER_DEPLOY`) refuses uploads, imports and runs with DEPLOY_READ_ONLY; state lives in a temporary folder.
- `gate.py` refuses reads with RUN_IN_PROGRESS, RUN_FAILED or NOT_RUN.
- `Store.scoreboard()` without a workspace returns no accuracy and an empty coverage list; accuracy is served per workspace.
- Evidence cells return EVIDENCE_CELLS_UNAVAILABLE when the source document is not part of the run or is not a workbook.
- Data directory: `ROADSTER_DATA_DIR`. Default is `.private/api-data` inside the repository, which git ignores.
- Open: `contracts/openapi.yaml` still describes the old demo workspace (TODO P2-36).
