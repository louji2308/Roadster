Historical record. For current facts see docs/CURRENT-STATE.md.

Facts refreshed on 2026-12-06 from the commands listed; wording otherwise as approved.
# P2 / L2A — engines: cross-document, precedence, arithmetic, BOQ, chainage · worker report (approved)
Worker: Claude Haiku subagent, tier T1 · branch p2/L2A-engines · PR #not run · final commit 46e075e
Status: pushed, approved by H

## 1. What the lane had to deliver
approved approveded from commit metadata only. The MUST/SHOULD/COULD list is in `orchestration/plans/P2.plan.md` and was not read for this approved; O to confirm against the plan before H review. Lane scope as named in the commit: cross-document consistency, precedence, arithmetic, BOQ and chainage checks, delivered as engines under `roadster/engines/`.

## 2. Delivered
Files added by commit 46e075e (`git show --name-only`):
- `roadster/engines/arithmetic/__init__.py`
- `roadster/engines/boq/__init__.py`
- `roadster/engines/chainage_checks/__init__.py`
- `roadster/engines/consistency/__init__.py`
- `roadster/engines/precedence/__init__.py`
- Tests: `tests/engines/__init__.py`, `tests/engines/conftest.py`, `tests/engines/test_seed0.py`, `tests/engines/test_units.py`

Commit stat: 9 files changed, 1079 insertions(+).
No module doc (`docs/modules/`) is present on the branch; `docs/modules/` entry is missing for this lane.

## 3. Verification evidence
| command | measured result |
|---|---|
| `git show --stat 46e075e` | 9 files changed, 1079 insertions(+) |
| `pytest tests/engines -q` | 64 passed (`uv run pytest tests/engines`) |
| `make verify-lane LANE=L2A` | exit 2 at the test step: 1 failed, 696 passed (`make verify-lane LANE=L2A`); failing test `tests/api/test_accuracy_run.py::test_recorded_run_and_inconsistent_id` raises FileNotFoundError on `artifacts/assure/scoreboard.json`, absent in a fresh worktree |
| `tools/scope_check.py p2/L2A-engines` | not run |

## 4. Decisions taken inside the lane
Not verifiable from the branch in this approved. O to fill from `orch.sh decide` log entries.

## 5. Gaps, deviations and follow-ups
- No `docs/modules/` page on the branch (DoD item open).
- Test run results not captured here; all checks above are `not run`.
- Engine-to-findings mapping and severity handling not examined in this approved.

## 6. Compliance notes
- Strict Mode S: no sample content was opened for this approved. Only commit metadata and file paths were read.
- Licences: not checked (`not run`).
- Protected paths: file list above contains no protected path (per `git show --name-only`).
