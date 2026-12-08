Historical record. For current facts see docs/CURRENT-STATE.md.


# P1 / L1B — Ledger & normalisation · worker report (DRAFT)
Worker: Claude Haiku subagent, tier T1 · branch p1/L1B-ledger-normalisation · PR: none found · lane commit 45044f0
Status: blocked — awaiting H approval and V; this draft is not the report file.

## 1. What the lane had to deliver
C1 persistence, Decimal chainage, header normalisation, span grammar, empty states,
table-to-claims and rule-based entity matching; units normalisation was SHOULD,
and matcher/classifier hooks were COULD.

## 2. Delivered
- `roadster/ledger/`: chainage and span parsing, empty states, number parsing, claims and persistence.
- `roadster/match/`: header vocabulary, header normalisation, YAML entity rules and matcher.
- `tests/ledger/` and `tests/match/test_entities.py`: synthetic tests.
- `docs/modules/ledger.md` and `docs/modules/match.md`: module documentation.

## 3. Verification evidence
- `make verify-lane LANE=L1B` on merged worktree 5d59ac8: pass; 400 tests, one warning; scope 25 paths.
- `make verify-fast`: pass; 400 tests, one warning; contract and confidentiality checks passed.
- `uv run python -c 'import roadster.ledger, roadster.match'`: pass.
- `uv run pytest -q tests/ledger`: pass; `uv run pytest -q tests/match/test_entities.py`: 17 passed.
- `uv run pytest -q tests/ledger/test_spans.py`: failed; file not found.
- Licence check within verify-lane: 47 records; review warnings for lightningcss and hypothesis (MPL-2.0).
- Rendered module-document page counts: not run. Independent V verification: not run in this session.

## 4. Decisions taken inside the lane
- Reconciliation: count criteria only when checked evidence establishes the stated condition.
- Leave SHOULD units conversion and COULD plugin hooks as residual rather than claiming completion.
- Treat report approval as pending; do not create `docs/reports/P1/L1B.md` before H approval.

## 5. Gaps, deviations and follow-ups
- L1B.02: exact span example is absent from the named tests.
- L1B.03: vocabulary loader does not validate names against Claim attributes; no vocabulary decision found.
- L1B.05: named span test file absent; `read_span` returns a reason-bearing `ParseProblem`, not an INCONCLUSIVE marker.
- L1B.11 and L1B.15: units conversion and plugin hooks remain residual.
- L1B.13: both docs exist, but rendered one-page limits are unverified.
- L1B.16: H approval and report commit are pending.

## 6. Compliance notes
- Excluded sample, Demo, private and public-data paths were not opened in this session.
- No lane code or protected paths were edited in this session; merged worktree includes origin/main.
- Dependency licences were checked by verify-lane; the two review warnings remain.

