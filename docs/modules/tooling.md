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

## Limits

- `scope_check` parses the plan table; a re-worded `owns` cell can break it — keep backticked paths.
- Ignore checks assert policy, not absence of content; the human still reviews the diff before a public push.
- `docker-config` needs a local Docker CLI and is not part of `verify-fast`.
- `fetch_public.sh` lists public sources only; it never fetches sample or private material.
