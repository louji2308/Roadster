# Fresh-clone test — source archive

Status (2026-12-08): this is a record of an earlier archive run. The current suite collects 789 tests (see `docs/CURRENT-STATE.md`). The current archive `submission/roadster-source.zip` has not been through this test.

Prototype; confers no right or preference in any NHAI procurement.

**Result: NOT PASSING.** `make bootstrap` and `make demo` work from the archive alone.
`make verify-fast` fails: one test module needs an excluded plan file, and the
confidentiality check needs a git repository the archive does not carry.

## Setup

- Archive tested: the earlier `submission/roadster-source.zip` (656,652 bytes, 505 entries).
  A later archive (1,535,318 bytes, 627 entries, source commit 0aa7482, built by `make archive`
  from `git archive HEAD` with exclusions; see `submission/sanitisation-report.txt`, RESULT: PASS)
  has not been through this test.
- Extracted with Python `zipfile` into `C:\Users\LOUJAN B\AppData\Local\Temp\archive-clone`.
  The directory has no `.git`, no `orchestration/`, no `docs/source/`, no `artifacts/`,
  no `Demo/`, no `data/public/`, no `.private/`, no `ui/node_modules/`, no `.venv/`.
- Shell: Git Bash, `make` from the default path. Python 3.12 via `uv`.

## Results

| Command | Result | Notes |
|---|---|---|
| `make bootstrap` | PASS (exit 0) | `uv sync --python 3.12` installed 53 packages including `roadster==0.0.1`; ends with `bootstrap ok - next: make verify-fast`. |
| `make verify-fast` | FAIL (exit 2) | Sub-steps below. `make` stops at the first failing step (`test`). |
| `make demo` | PASS (stopped by timeout) | Prints `mode SYNTHETIC · contracts 1.0.0` and `api http://127.0.0.1:8000/api/meta`, then `demo running`. Stopped with `timeout 60`; port 8000 was free afterwards. |

### `make verify-fast` sub-steps

| Step | Result |
|---|---|
| `ruff check .` (lint) | PASS — all checks passed |
| `mypy` (typecheck) | PASS — no issues in 192 source files |
| `pytest` (test) | FAIL — 664 passed, 6 failed, all in `tests/unit/test_scope_check.py`. The module reads `orchestration/plans/P0.plan.md`, which the archive excludes (`FileNotFoundError`). |
| `contract_check.py` | PASS — schemas, openapi-refs, fixtures, enum-parity, configs all ok |
| `check_confidentiality.py` | FAIL — 5 problems, `ignored but must be tracked` for `contracts/models.py`, `contracts/openapi.yaml`, `roadster/cli.py`, `docs/IMPLEMENTATION_PLAN.md`, `tools/orch.sh`. The check runs `git check-ignore`; the unzipped directory has no `.git`, so git resolves to the enclosing repository (`C:/Users/LOUJAN B`) and applies its ignore rules. |
| `licence_check.py` | PASS — 48 dependency licence records, 2 WARN (`lightningcss`, `hypothesis` MPL-2.0, review only) |

Because `make` stops at `test`, the last three steps were run separately with `make` targets
(`make contract-check`, `make confidentiality-check`, `make licence-check`) to record each one.

## Open items (not fixed in this lane)

1. `tests/unit/test_scope_check.py` depends on `orchestration/plans/`, which the source archive excludes by design. Fix options: skip those tests when the plan file is absent, or move the scope tests out of `verify-fast`.
2. `tools/check_confidentiality.py` depends on a git repository. Fix option: detect a missing `.git` and skip with a clear message, or run the check only in a git checkout.
3. Neither file is in this lane's owned paths; both are reported to O.

## Reproduce

```
& 'C:\Program Files\Git\bin\bash.exe' -lc 'make bootstrap'
& 'C:\Program Files\Git\bin\bash.exe' -lc 'make verify-fast'
& 'C:\Program Files\Git\bin\bash.exe' -lc 'timeout 60 make demo'
```

Run each from `C:\Users\LOUJAN B\AppData\Local\Temp\archive-clone` after extracting `submission/roadster-source.zip` there.
