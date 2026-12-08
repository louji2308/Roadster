Historical record. For current facts see docs/CURRENT-STATE.md.

# P0 / L0A — Tooling & scaffold · worker report

Worker: freebuff (DeepSeek V4.1 Flash), tier T2 · branch `p0/L0A-tooling-scaffold`
· PR [#1](https://github.com/louji2308/Roadster/pull/1) · claim ref `claim/P0-L0A`
· final commit at time of writing: `a5e5b99` · status: **lane complete, awaiting V**.

## 1. What the lane had to deliver

From the P0 plan, L0A's MUST was "path-only ignore policy, scope check, envcheck, licence
check, Make targets, FastAPI/pytest hello, CLI stub"; SHOULD was Docker Compose and the demo
skeleton; COULD was fetching public docs. The lane's job was to make a fresh checkout
reproducibly startable and verifiable, without reading any document content.

## 2. Delivered

### Application skeleton
- `pyproject.toml` — Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, ruff + mypy (lenient)
  + pytest + hypothesis; `uv` is the single dependency source (`uv.lock` committed).
- `roadster/__init__.py`, `roadster/cli.py` — `roadster --version`, `roadster doctor`,
  `roadster demo`.
- `roadster/api/app.py` — FastAPI app exposing `/api/meta`, validated against the frozen
  OpenAPI `ApiMeta` schema; reports `contract_version` and `mode`.
- `requirements/all.txt` — pip fallback that installs `-e .[dev]`, so there is one pin list.

### Verification tooling (all offline, no network, no model)
| Tool | Guarantees |
|---|---|
| `tools/contract_check.py` | JSON Schema validity, OpenAPI `$ref` resolution, synthetic-fixture validation, model↔schema enum parity, policy configs |
| `tools/scope_check.py` | `git diff origin/main` stays inside the lane's `owns` column, plus shared paths (tests, module docs, lockfiles, licences, README) |
| `tools/check_confidentiality.py` | path-only `git check-ignore` assertions for `.private/`, `Demo/NH*/`, `data/public/`, env and build dirs |
| `tools/licence_check.py` | `LICENSES.csv` covers every dependency; forbidden tokens (AGPL, SSPL, BUSL, PyMuPDF, Ultralytics) fail |
| `tools/envcheck.sh` | python/uv/node/pnpm/git/docker versions, RAM, free disk; non-zero if python < 3.12 |
| `tools/fetch_public.sh` | dry-run listing of public NHAI/MoRTH sources; never touches private data |

### Make surface
`bootstrap`, `verify-fast`, `verify-lane LANE=…`, `verify-phase PHASE=…`, `contract-check`,
`confidentiality-check`, `licence-check`, `scope-check`, `lint`, `typecheck`, `test`,
`demo`, `envcheck`, `docker-config`.

### Packaging and docs
`docker/Dockerfile`, `docker/compose.yaml` (local-only, no hosted services),
`LICENSES.csv`, `README.md` quick start, `docs/modules/tooling.md` (module doc, now also
carrying the measured verification table).

### Tests
12 tests: `tests/unit/test_cli.py`, `tests/unit/test_scope_check.py`,
`tests/contract/test_contracts.py`, `tests/contract/test_api_meta.py`. They cover CLI exit
codes, scope-check accept/reject, schema/OpenAPI/fixture parity, and the `/api/meta` shape.

## 3. Verification evidence (measured, not asserted)

Run on Windows 11 / Git Bash, Python 3.12 via uv 0.12.3, GNU Make 4.4.1:

| Command | Result |
|---|---|
| `make bootstrap` | ok |
| `make verify-fast` | ruff clean · mypy clean (16 files) · **12 passed** · contracts agree · 10 private paths ignored · 11 licence records |
| `make verify-lane LANE=L0A` | `scope ok: 27 path(s) within L0A` |
| `make demo` | `GET /api/meta` → `{"contract_version":"1.0.0","mode":"SYNTHETIC"}` |
| `make envcheck` | python 3.12, uv 0.12.3, node v24.22.3, pnpm 11.24.0, docker 27.5.1, 15.3 GiB RAM, 70G free |
| `make docker-config` | `compose ok` |
| fresh clone → bootstrap + verify-fast + verify-lane | exit 0 |

## 4. Decisions taken inside the lane

1. **One dependency source.** `uv`/`pyproject.toml` owns pins; `requirements/all.txt` is a
   pip fallback that installs the project extra instead of duplicating a pin list.
2. **`contracts/**` is excluded from ruff.** That path is O-owned; ruff was reformatting
   `contracts/protocols.py`, so the change was reverted and the path excluded instead.
3. **No review-notice HTTP header.** An em dash cannot be latin-1 encoded in a header
   (`UnicodeEncodeError`); the MANDATORY "MACHINE-GENERATED — FOR OFFICER REVIEW" notice
   belongs in the UI band and exports, not in `/api/meta`.
4. **No recursive `$(MAKE)`.** `verify-lane` calls `scope_check.py` directly, because a
   recursive make breaks when the make path contains a space (the Windows default here).
5. **Lockfiles are shared paths.** `uv.lock`/`pnpm-lock.yaml` regenerate from whichever
   manifest a lane owns, so they sit in the scope allowlist rather than tripping it.
6. **Scaffold exception, later removed.** L0A's `owns` column omitted `roadster/**`
   although its MUST named the API/CLI hello; a narrow documented exemption was added and
   an `ASK` raised. O amended the plan at 10:50 IST, so the exemption was deleted and scope
   re-verified.

## 5. Deviations, gaps and follow-ups

- **Docker:** the `compose config` check passes with a standalone CLI + Compose plugin; no
  engine runs on the host, so no container was started. `verify-fast` does not include it.
- **`make verify-phase`** exists but is O's phase gate; it was never invoked for P0 as a whole.
- **Enforcement gap, not a defect:** `check_confidentiality.py` asserts ignore *policy*; it
  cannot prove absence of content. The human still reviews the diff before a public push.
- **Windows-only friction** (host-specific, worth knowing for other workers): `make` and the
  Docker CLI had to be installed user-space; `TZ=Asia/Kolkata` does not resolve here, so IST
  stamps need arithmetic; `uv` supplies Python 3.12 because only 3.11.9 is present.
- Remaining work is not L0A's: P0 closes when V verifies PR #1 and PR #2 and O runs the gate.

## 6. Compliance notes

No sample content was opened, printed, quoted or derived from. Nothing in this report is
sample-derived: the figures are counts, flags, exit codes and synthetic-value echoes. No
hosted model, OCR or search API is in the pipeline. No protected path was modified.
