# Tooling (L0A)

Purpose: make a fresh checkout reproducibly startable and verifyable, and enforce the
project's path and licence rules without reading any document content.

## Entry points (`make`)

| Target | Does |
|---|---|
| `bootstrap` | `uv sync --python 3.12` — creates `.venv`, installs the app + dev group |
| `verify-fast` | lint (ruff), types (mypy), tests (pytest), contract-check, confidentiality, licences |
| `verify-lane LANE=L1A` | `verify-fast` plus `scope-check` for the lane |
| `contract-check` | JSON Schema validity, OpenAPI `$ref` resolution, fixture validation, enum parity, policy configs |
| `confidentiality-check` | path-only `git check-ignore` assertions for `.private/`, `Demo/NH*/`, `data/public/`, env/build paths |
| `licence-check` | `LICENSES.csv` completeness and forbidden-licence scan (AGPL/SSPL/BUSL/Ultralytics/PyMuPDF) |
| `scope-check LANE=…` | diff against `origin/main` must stay inside the lane's `owns` column from the phase plan |
| `demo` | boots the API on 127.0.0.1:8000 and prints `/api/meta` |
| `envcheck` | python/uv/node/pnpm/git/docker versions, RAM, free disk |

## Inputs / outputs

- Inputs: `contracts/**`, `policy/**`, `registry/**`, `orchestration/plans/P<N>.plan.md`, `LICENSES.csv`.
- Outputs: exit codes and one-line-per-problem reports. No files are written; no network calls.

## Current checks (2026-12-08, `ecb2570`)

- `uv run pytest tests -q -p no:warnings`: exit 0, 789 tests collected (7 min 49 s).
- `uv run ruff check .`: all checks passed.

## Verified in P0 (L0A, historical)

Measured on the worker host (Windows 11, Git Bash, Python 3.12 via uv 0.12.3, GNU Make 4.4.1):

| Command | Result |
|---|---|
| `make bootstrap` | ok |
| `make verify-fast` | ruff clean, mypy clean (16 files), 12 passed, contracts agree, 10 private paths ignored, 11 licence records |
| `make verify-lane LANE=L0A` | `scope ok: 27 path(s) within L0A` |
| `make demo` | `GET /api/meta` → `{"contract_version":"1.0.0","mode":"SYNTHETIC"}` |
| `make envcheck` | python 3.12, uv 0.12.3, node v24.22.3, pnpm 11.24.0, docker 27.5.1, 15.3 GiB RAM |
| `make docker-config` | `compose ok` (standalone CLI + Compose plugin, no engine) |
| fresh clone → the three above | exit 0 |

## Limits

- `scope_check` parses the plan table; a re-worded `owns` cell can break it — keep backticked paths.
- Ignore checks assert policy, not absence of content; the human still reviews the diff before a public push.
- `docker-config` needs a local Docker CLI and is not part of `verify-fast`.
- `fetch_public.sh` lists public sources only; it never fetches sample or private material.
