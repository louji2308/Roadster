Historical record. For current facts see docs/CURRENT-STATE.md.

Facts refreshed on 2026-12-06 from the commands listed; wording otherwise as approved.
# P3 / L3B — assure: scoreboard, coverage, assurance route · worker report (approved)
Worker: Claude Haiku subagent, tier T1 · branch p3/L3B-assure · PR #not run · final commit 5afd027
Status: pushed, approved by H

## 1. What the lane had to deliver
approved approveded from commit metadata only. The MUST/SHOULD/COULD list is in `orchestration/plans/P3.plan.md`, not read for this approved; O to confirm. Commit subject: scoreboard, coverage and assurance route (accuracy card and coverage certificate per AGENTS §0).

## 2. Delivered
Files added or changed by commit 5afd027 (`git show --name-only`):
- API: `roadster/api/routes/assurance.py`
- Assure package: `roadster/assure/__init__.py`, `coverage.py`, `paths.py`, `runner.py`, `scoreboard.py`, `wilson.py`
- CLI: `roadster/cli.py`
- Tests: `tests/assure/test_assure_api.py`, `test_assure_cli.py`, `test_assure_paths.py`, `test_assure_scoreboard.py`, `test_assure_wilson.py`

Commit stat: 13 files changed, 655 insertions(+). No `docs/modules/` page on the branch.

## 3. Verification evidence
| command | measured result |
|---|---|
| `git show --stat 5afd027` | 13 files changed, 655 insertions(+) |
| `pytest tests/assure -q` | 35 passed (`uv run pytest tests/assure`) |
| `make verify-lane LANE=L3B` | not run |
| `make contract-check` | exit 0 (`make contract-check`) |

## 4. Decisions taken inside the lane
Not verifiable from the branch in this approved. O to fill from `orch.sh decide` entries.

## 5. Gaps, deviations and follow-ups
- Wilson interval and scoreboard numbers not checked in this approved; no accuracy figure is claimed here.
- No `docs/modules/` page on the branch.
- Test results not captured; all checks are `not run`.

## 6. Compliance notes
- Strict Mode S: no sample content opened. Only commit metadata and file paths read.
- Accuracy numbers must come from a recorded run (AGENTS §2.3); none stated here.
- Licences: not checked (`not run`).
