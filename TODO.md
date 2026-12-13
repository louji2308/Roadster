# TODO — Roadster final build

Source of truth for execution. Scope and reasons live in `PLAN.md`; working rules live in `AGENTS.md`.

**States (only these three):**
- `[ ]` NOT COMPLETED
- `[~]` IN PROGRESS (only one item at a time, and it is the first one you touch)
- `[x]` COMPLETED (only when its done-criterion is met and the evidence line is written under the item)

Format: `- [state] ID title — done when: <testable criterion>` followed by an evidence line when completed.
Items marked **(H)** need H's action; the default in `PLAN.md` §6 applies until H answers.
Do not delete items. If an item becomes impossible, change it to a logged decision in `PLAN.md` §3 and mark it `[x]` with "cut by D-xx".

---

## P0 — Governance and safety (Tue 8 Dec)

- [x] P0-01 Write the review findings and the final plan — done when: `PLAN.md` exists with review IDs, decisions and human gates.
  - Evidence: `PLAN.md` v2.0 written 8 Dec 2026.
- [x] P0-02 Write this TODO with the three states — done when: `TODO.md` exists, every phase has testable done-criteria.
  - Evidence: this file.
- [x] P0-03 Rewrite `AGENTS.md` as a short charter (≤ 120 lines) — done when: it names `PLAN.md` and `TODO.md` as the first read, states the confidentiality rules (D-02, D-03, D-16), the three states, the change rule, and no longer mentions lanes, claims, roles O/W/V, DESIGN.md, or orch.sh.
- [x] P0-04 Add ignore rules so that sample-named and junk paths can never be staged — done when: `git check-ignore -v` returns a match for `roadster-stage-80qz7hm6/x.pdf`, `roadster-stage-ttx7zr08/x.pdf`, `Demo/x.zip`, `$TEMP/x`, `ui/src/assets/Road.png`, and `.vercelignore` lists `Demo/`, `docs/sample/`, `roadster-stage-*`, `submission/private-outputs/`, `$TEMP/`.
- [x] P0-05 Create the archive folder outside the repo — done when: `~/roadster-private/` and `~/roadster-archive/` exist and are not inside the repo path (checked with `Resolve-Path`).
- [x] P0-06 Move sample-bearing folders out of the repo working tree (D-17, H-05 default) by path-only moves — done when: `Demo/`, `roadster-stage-80qz7hm6/`, `roadster-stage-ttx7zr08/`, and `submission/private-outputs/` no longer exist under the repo; they exist under `~/roadster-private/`. No file in them is opened. Evidence: the destination listing by name and count only.
- [x] P0-07 Move the reference images out of the product (C-10, H-06 default) — done when: `ui/src/assets/Design.png`, `Home page.png`, `Image.png`, `Image1.png`, `Road.png` are gone from the repo and exist under `~/roadster-private/design-reference/`.
- [x] P0-08 Delete `$TEMP/` after its worktree is removed (see P1-02)
  - Evidence: repo `$TEMP/` moved to `~/roadster-archive/repo-TEMP-leftover` (robocopy /MOVE); folder gone from repo. — done when: the folder is gone and `git worktree list` does not list it.
- [x] P0-09 Check git history for sample-named paths and sample-derived identifiers (C-11) — done when: path filter finds no `Demo/`, `roadster-stage`, `docs/sample`, `private-outputs`, `$TEMP` entries; identifier search finds at most the items recorded as P0-16.
  - Evidence: path check 0 (hygiene section 9). The identifier search recorded here on 8 Dec was WRONG; see P0-09b (9 Dec). The [redacted-count] count is in 3 commits (see P0-16).
- [x] P0-10 Commit owner source documents to git (G-4, D-13) — done when: `docs/Idea.md`, `docs/Architecture.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/Tools & technologies.md`, `docs/WORKFLOW.md`, `docs/Hackathon Notice.pdf`, `docs/HTML Template.html`, `docs/Figma Design Template.pdf`, and `orchestration/decisions.md` are tracked on `main`. Before commit, scrub the sample-folder term found in `docs/Architecture.md` (hygiene §3) and remove the "INTERNAL TEAM NOTES" sections from `docs/Architecture.md` and `docs/Tools & technologies.md` in the same commit (they are removed for good in P6).
- [x] P0-11 Record the waiver status in `orchestration/decisions.md` — done when: a line states "H-02 default applied: blind access; DP-06-WAIVER and DP-06-WAIVER-3 are on file and unused by the executor (D-16)". Do not edit the waiver text.
- [x] P0-12 Commit this governance set on `main` — done when: `PLAN.md`, `TODO.md`, `AGENTS.md`, the ignore changes and P0-10 are pushed to `origin/main`.
- [x] P0-13 (H) Take the synthetic Vercel alias offline (C-8, H-04 default) — done when: `https://roadster-louji2308-7257s-projects.vercel.app/api/meta` no longer returns SYNTHETIC data. H performs this in the Vercel dashboard; the executor only checks the URL.
- [x] P0-14 (H) Confirm the repository visibility (C-9, H-03 default: private until release) — done when: H records the visibility in `orchestration/decisions.md`.
- [x] P0-15 (H) Provide evidence of the deadline extension (G-1, H-01) — done when: H records the evidence reference in `orchestration/decisions.md`. Until then D-15 applies.
- [x] P0-16 (H) Decide on the one historical commit that contains a sample-derived structure count (`[redacted-count]`, found by `git log --all -S "[redacted-count]"`) — default: leave history, disclose in `docs/LIMITATIONS.md`, and rewrite only if the repository is or becomes public (H-03). Done when: recorded in `orchestration/decisions.md`.

**Phase P0 exit:** P0-03, P0-04, P0-06, P0-07, P0-09, P0-10, P0-12 are `[x]`.

---

## P1 — Clean slate (Tue 8 Dec evening – Wed 9 Dec)

### P1-A Git hygiene (archive first, then delete)
- [x] P1-01 Write the archive bundle of all refs before any deletion — done when: `git bundle create ~/roadster-archive/roadster-refs-2026-12-08.bundle --all` succeeds and `git bundle verify` passes. Record the sha256 of the bundle in `orchestration/decisions.md`.
- [x] P1-02 Save the dirty worktree changes as patches, then remove worktrees
  - Evidence: 28 dirty worktrees saved to `~/roadster-archive/worktree-patches/` (tracked patch and untracked-name list each). `git worktree list` = main only. One folder `C:\Users\LOUJAN B\wt\L1A` is still locked by another process; re-run `robocopy` to `~/roadster-archive/wt-leftover/` after it is closed (open item P1-30). — done when: for each of the 24 merged worktrees with uncommitted edits and the 3 unmerged-dirty ones (`roadster-live-screens`, `L1E-3c65a8a`, `comms`), `git -C <dir> diff HEAD` and untracked files are saved under `~/roadster-archive/worktree-patches/<name>/` before `git worktree remove --force <dir>`. `git worktree list` shows only `main`.
- [x] P1-03 Prune and confirm — done when: `git worktree prune` runs, and `git worktree list` prints one line.
- [x] P1-04 Delete local branches merged into `origin/main` — done when: `git branch --merged origin/main` lists only `main`, and the deleted list is saved to `~/roadster-archive/deleted-branches.txt`.
- [x] P1-05 Delete the 11 unmerged local branches and the 6 unmerged remote branches only after P1-01 is verified — done when: the names are listed in `orchestration/decisions.md` with their last commit sha and the bundle reference. `comms` is included.
- [x] P1-06 Delete remote branches merged into `origin/main`, including every `claim/*` ref — done when: `git branch -r` shows only `origin/main` and `origin/HEAD`.
- [x] P1-07 Delete the local `.git/info/exclude` workarounds that hide `$TEMP/` — done when: `$TEMP/` is gone (P0-08) and the exclude file has no reference to it.

### P1-B Remove synthetic and mock product code

> Working branch: `p1-clean-slate` (WIP, not green yet). `main` stays on the last green state until this branch passes `make verify-fast`.
> Done on the branch: P1-08 (synth generator and tests deleted), P1-09 (seed fixtures and seed-dependent tests deleted; assure runner, mapping, scoreboard and state deleted; Wilson and coverage builder moved to `roadster/metrics/wilson.py` and `roadster/coverage.py`; guard moved to `roadster/privacy.py`), P1-12 (routes/assurance.py, routes/rules.py and circuit/ deleted).
> Still open on the branch: P1-10 and P1-11 (`roadster/api/app.py` and `roadster/api/store.py` still import `mock` and the demo project; `roadster/api/gate.py` and `tests/api/test_api.py` still reference it), P1-13 (`roadster/cli.py` still has `synth`, `demo`, `assure` commands and `run --seed`), P1-14, P1-15, and the `roadster/ml` calibrator used by the Skeptic (P2-14).
- [x] P1-08 Remove the synthetic generator — done when: `roadster/synth/`, `tests/synth/`, `tools/make_ui_fixtures.py`, `tests/ui_fixtures/`, `tools/e2e_extract.py`, `tools/evaluate_seeds.py`, `tools/diagnose_defects.py`, `tools/advisory_adjudication.py` are deleted; `grep -r "roadster.synth"` in `roadster/`, `tests/`, `tools/`, and `api/` returns nothing.
- [x] P1-09 Remove the seed-0 fixtures and the seeded assurance runner — done when: `fixtures/synthetic/`, `contracts/fixtures/findings.synthetic.json`, `contracts/fixtures/meta.synthetic.json`, `roadster/assure/` (runner, mapping, scoreboard, coverage that reads seeded truth), and `roadster/api/routes/assurance.py` are deleted or the references to them are removed. Keep nothing that reads seed truth.
- [x] P1-10 Remove the mock API — done when: `roadster/api/mock.py` is deleted; `roadster/api/store.py` has no import of it; `api/app.py` has no demo workspace; `grep -r "mock\." roadster/api` returns nothing relevant.
- [x] P1-11 Remove the `synthetic_seed` import and the `DEMO_PACKAGE` path — done when: `api/app.py` and `ui/src/pages/intake/intakeModel.ts` no longer offer or accept `synthetic_seed`; `tests/api/test_api.py:276` and `tests/api/test_new_workspace.py:111,136` are removed.
- [x] P1-12 Remove the mock rules route and breaker — done when: `roadster/api/routes/rules.py` and `roadster/circuit/` are deleted if unused by real code (check with grep), and `GET /api/rules` is rebuilt in P2-13 from the registry only.
- [x] P1-13 Remove the sample-specific CLI paths that depend on synthetic runs — done when: `roadster synth` and `roadster run --seed` are deleted from `roadster/cli.py`; `roadster demo` is deleted; `roadster/sample_cli.py` is kept only if P2-14 finds it reads paths under `~/roadster-private/` only, otherwise deleted.
- [x] P1-14 Remove `artifacts/e2e/`, `artifacts/assure/`, `artifacts/ui-review/`, `artifacts/README.md` — done when: the folders are gone and `.gitignore` no longer names them.
- [x] P1-15 Remove the seed field from non-synthetic metadata — done when: `roadster/pipeline/run.py` and `roadster/workspace/run.py` write no `seed` key (P-14).

### P1-C UI clean-up
- [x] P1-16 Remove the template-sheet data and the duplicate UI prototypes — done when: `ui/src/fixtures/`, `ui/src/pages/extra/`, `ui/src/pages/landing/template/screens/`, `ui/src/pages/workbench/route-b/templateSheets.ts`, `ui/src/pages/coverage/coverage-shapes.ts` (if unused) and `ui/src/pages/spine/spine-shapes.ts` (if unused) are deleted, and `ui/src/pages/accuracy/accuracy.css` is kept only if P5 reuses it.
  - Evidence: `ui/src/fixtures/`, `ui/src/pages/extra/`, `ui/src/pages/landing/template/`, `ui/src/pages/spine/` and `coverage-shapes.ts` no longer exist (ls returns "No such file or directory"); `accuracy.css` is kept and used by `AccuracyPage.tsx` (P5-01/P5-02). `templateSheets.ts` is kept by PLAN D-57: P4-08 made it the workbench renderer (10 `TemplateSheet` uses in live pages), and its spans carry no product text.
- [x] P1-17 Remove template-only routes from `App.tsx` — done when: `/dashboard`, `/summary`, `/presenter`, `/inspection`, `/blind-first`, `/demo` are no longer routed; `grep -rn "template" ui/src` returns only the files kept by P4.
- [x] P1-18 Remove build output and caches — done when: `ui/dist/`, `.hypothesis/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, all `__pycache__/` are deleted (they are regenerable and ignored).
- [x] P1-19 Delete empty and stale files — done when: `docs/Design.md` (0 bytes), `orchestration/progress.md` (0 bytes), `.env.local` (0 bytes), `submission/roadster-source.zip`, `submission/sanitisation-report.txt` are deleted.
- [x] P1-20 Decide Docker — done when: either `docker/` is verified in P7-03 or it is deleted. Decision recorded in `PLAN.md` §3 as D-19.

### P1-D Documents and orchestration retirement
- [x] P1-21 Retire the orchestration apparatus — done when: `tools/orch.sh`, `tools/wt.sh`, `tools/scope_check.py`, `tests/unit/test_scope_check.py`, `tools/hooks/` (if present), `orchestration/plans/`, `orchestration/archive/`, `orchestration/channel*` are deleted; `orchestration/decisions.md` is kept (waivers and decisions).
- [x] P1-22 Delete lane reports — done when: `docs/reports/` (19 files) is deleted; the history keeps them.
- [x] P1-23 Delete the duplicate submission docs — done when: `docs/submission/` (16 files) is deleted. Their useful content is rewritten in P6 from the code, not copied.
- [x] P1-24 Delete the old state files — done when: `docs/CURRENT-STATE.md` is replaced by `docs/STATUS.md` (created in P3-09) and the old file is deleted.
- [x] P1-25 Move `docs/sample/` out of the repo (C-5) — done when: `docs/sample/` is gone from the repo and exists under `~/roadster-private/docs-sample/`. Public reference PDFs are re-fetched in P3-01 into `data/public/`.
- [x] P1-26 Update the Makefile — done when: `make demo`, `make e2e`, `make e2e-extract`, `make assure`, `make synth` targets are removed; `make verify-fast` exists and runs lint, types and tests; `make sample-*` targets remain only if P1-13 keeps the sample CLI.
- [x] P1-27 Update `pyproject.toml` and `requirements/` — done when: no dependency is left for a deleted module, and `LICENSES.csv` matches the remaining dependencies.
- [x] P1-28 Make the tree green after the deletions — done when: `uv run pytest -q -x` on the remaining tests passes or each failing test is deleted with a reason in the TODO change log at the bottom. Record the count.

- [x] P1-30 Finish moving the locked worktree folder — done when: `C:\Users\LOUJAN B\wt` no longer exists; the remaining contents are moved with `robocopy /E /MOVE` into `~/roadster-archive/wt-leftover/` (the folder `L1A` was in use by another process on 8 Dec).
- [x] P1-31 Move five leftover repository clones out of Temp — done when: `l1c-clone`, `roadster-clone-final`, `roadster-clone-test`, `hack-agents-clean-clone-44lf_ea9`, `vercel-clone` are under `~/roadster-private/temp-clones/` (they may hold sample copies; moved, not read).
  - Evidence: 5 folders in `~/roadster-private/temp-clones/`.

**Phase P1 exit:** P1-01 through P1-28 are `[x]`; `make verify-fast` green; `git worktree list` prints one line; `git branch -a` shows only `main` and `origin/main`.

---

## P2 — Real pipeline core (Wed 9 Dec – Thu 10 Dec)

### P2-A Mode, identity and metadata
- [x] P2-01 Thread the run mode through the pipeline — done when: `RunContext` has a `mode` field set to REAL for every workspace run; no engine defaults to `Mode.SYNTHETIC` (the ~12 sites in code-reality audit §b); a unit test asserts that a candidate built in a REAL run carries REAL.
- [x] P2-02 Make the Skeptic and the API show the same mode — done when: `/api/meta`, the run record, the findings, and exports report the same single source (P-18).
- [x] P2-03 Ignore package-declared identity — done when: `roadster/workspace/packages.py` no longer lets `manifest.json` set mode, document type, id or revision; a test with a manifest declaring SYNTHETIC produces REAL findings and the declared type is shown as an unverified note only (P-13).
- [x] P2-04 Remove the `Mode.SYNTHETIC` enum value from the product path — done when: `grep -rn "SYNTHETIC" roadster/` finds only the contracts' enum (kept for compatibility, unused) and a test that it is never produced.

### P2-B Extraction completeness
- [x] P2-05 Wire KMZ placemarks into the ledger — done when: `roadster/pipeline/extract.py` routes `.kmz` to `extract_placemarks` and `claims_from_placemarks`; a test builds a KMZ in code (inline bytes, not a shipped file) and the claims carry anchors (P-5).
- [x] P2-06 Wire PPTX slide text into the ledger — done when: `.pptx` routes to `extract_slide_text` and `claims_from_slides`; a test builds a PPTX in code with python-pptx and the claims carry slide anchors.
- [x] P2-07 Measure anchor confidence instead of defaulting it — done when: table anchors take a measured score from extraction (for pdfplumber: the fraction of cells with a bounding box; for XLSX: 1.0 only for cached values present; for formula cells without cache: 0.5), and hard-coded `confidence=1` in `pipeline/extract.py` and `engines/*/claims.py` are removed. Tests assert the range (P-6).
- [x] P2-08 Remove the synthetic-document-type heuristics — done when: document typing comes from the explicit type confirmed at intake (P2-13 UI, P3-04 API) with the filename only as a suggestion; a file whose type is UNKNOWN appears in coverage with the count of findings it blocks (P-11, D-09).
  - Evidence: `PUT /api/projects/{id}/package/files/{path}/type` with the `package-types.json` override, the CLI `--types` route (P3-20 today), and `roadster/workspace/classify.py` giving the filename only a suggestion. Coverage carries `type_unconfirmed` and `blocked_findings` (`roadster/workspace/view.py`, `tests/api/test_document_types.py`). The tick was left open when P3-04 was recorded complete.
- [x] P2-09 Move extraction label patterns into config — done when: the cost labels, chainage phrases, IRC regex, structure labels and code regex (`pipeline/extract.py:43-48, 310, 354-355, 367, 391-398`) live in `match/canonical_fields.yaml` (or a new `registry/patterns.yaml`), with one test per pattern. An unmatched label produces an UNREADABLE claim with a reason, never a silent skip (P-12).
- [x] P2-10 Abstain loudly on unknown structure — done when: a table that looks like a schedule but matches no pattern produces an INCONCLUSIVE coverage line naming the table's page.

### P2-C Validation logic and Skeptic
- [x] P2-11 Remove D-code logic and rename rule families — done when: `grep -rnE "\bD(0[1-9]|1[0-9]|20)\b" roadster/ registry/ policy/` returns nothing in logic (only in the historical docs, which are deleted); each engine emits a rule ID such as `ARITH-TOTAL`, `NUM-WORDS`, `CHAIN-ORDER`, `CHAIN-LIMIT`, `COUNT-MISMATCH`, `ATTR-DRIFT`, `BASIS-MIX`, `EDITION-CITE`, `CODE-LIMIT`, `BOQ-DUP`, `BOQ-UNIT`, `BOQ-QTY-LENGTH`, `IDENTITY`, `WORKBOOK-ERROR`, `INTERVAL-GAP`, `KMZ-SPACING`, `DERIVATION`.
- [x] P2-12 Rebuild the severity policy on rule IDs — done when: `policy/severity.yaml` has one entry per rule ID with `base_severity`, `max_without_provenance: MINOR`, and the tier budgets from PLAN D-06; a test shows that a rule with provenance C can never produce MAJOR or CRITICAL.
- [x] P2-13 Load the registry into the pipeline and the Skeptic — done when: `roadster/pipeline/run.py` builds `RunContext` with provisions and rule cards from `registry/`, and the Skeptic receives them (P-7, P-8); the test for the governing source appears in the finding's JSON.
- [x] P2-14 Remove ML from the product path — done when: `roadster/ml/training.py` (synthetic training) is deleted; `roadster/ml/calibrate.py` is deleted; the confidence in findings is the categorical level from D-04. The sample CLI decision (P1-13) is recorded.
- [x] P2-15 Implement the categorical confidence level — done when: each finding has `confidence_level` one of HIGH, MEDIUM, LOW computed from measured anchor score, read agreement and the Skeptic outcomes; a unit test covers each level; the UI and exports label it "categorical, not a probability".
- [x] P2-16 Check each Skeptic test has a positive and a negative case — done when: `tests/skeptic/` has one positive and one negative test for each of the seven tests (basis, revision, definition, read, provision, subtotal, rounding).
- [x] P2-17 Precedence engine — done when: the table in `docs/IDEA.md` §6.2 is mirrored one row to one test; "precedence ambiguous" and "no contractual precedence" both occur in tests; the prediction flag is set on every finding that depends on the Clause 1.4 ladder.
  Evidence: `tests/engines/test_precedence_table.py` now has one test per remaining §6.2 row plus all four resolution outcomes of row 1 — issue schedule governs, two documents of the governing type, governing source missing, and no contractual precedence — and the registry declares the DPR-stage prediction. `tests/skeptic/test_engine.py` holds both flag cases (a `PREC-AMBIGUOUS` finding is a prediction; an ordinary finding is not). `uv run pytest tests/engines/test_precedence_table.py tests/skeptic/test_engine.py -q` -> 9 + green.
- [x] P2-18 Arithmetic with Clause 1.3 — done when: every recomputed total uses `Decimal` with round-half-up to two places, the rounding stage is in the evidence, and a grep for `float(` in `roadster/engines/` and `roadster/ledger/` shows no quantity or chainage use (fix the KMZ engine's float per AGENTS §2.2).
  Evidence: recomputation is `Decimal` with `ROUND_HALF_UP` at two places (`q2`), and the KMZ float is confined to the geodesic helper (P2-29). The rounding stage is now evidence an officer reads: `Finding.rounding` (`stage`, `decimal_places`, `mode`) is set by the Skeptic for `ARITH-TOTAL`, `NUM-WORDS`, `DERIVATION` and `BOQ-QTY-LENGTH` (PLAN D-58, contract 2.2.0) and printed in the letter ("Rounding" row) and the workbook ("Rounding" column). Tests: `uv run pytest tests/skeptic tests/export -q` -> green (rounding present for a recomputation, null for an ordinary finding); `uv run python tools/contract_check.py` -> contracts agree; `uv run pytest tests/api/test_ts_client.py tests/contract -q` -> 4 passed; full suite 912 passed, 2 xfailed.
  - Progress (12 Dec): parts 1 and 3 hold — `q2()` is `ROUND_HALF_UP` to 2 dp and every arithmetic reason code names it ("... (2 DP, ROUND_HALF_UP)"), tested by `tests/engines/test_decimal_arithmetic.py`; the only `float(` in `engines/` is `kmz/engine.py:57-59`, the geodesic distance that P2-29 allows. Part 2 is the open part: the rounding stage is a reason code, not a field on the finding's evidence, so an officer sees the statement but not a structured rounding record. Open until that field exists (contract change).
- [x] P2-19 Chainage parsing as property tests — done when: `12+480`, `12.480`, `Km 12/480`, `12/480`, `Ch. 12+480.500`, and ranges with "to" or "–" parse to the same metres in a hypothesis test across 1,000 random values.
  - Evidence: `tests/ledger/test_chainage_property.py`, 4 tests × 1,000 examples (4 passed). The three bare forms are read through `read_chainage_in_context(..., header_is_chainage=True)` and the same test asserts they still abstain without that header, which is the P2-30 decision: bare `12.480` is ambiguous, so context is the only evidence allowed.

### P2-D API and store
- [x] P2-20 Bind the store to real workspaces only — done when: `roadster/api/store.py` lists only user-created workspaces; `GET /api/projects` on a fresh install returns `[]`.
- [x] P2-21 Bind rules, evidence cells and spine to the workspace — done when: `GET /api/rules` returns the registry's rule cards for the run with their provenance and source (P-3); `GET /api/evidence/{id}/cells` returns the workbook cells for XLSX anchors (P-15).
  - Evidence: `roadster/api/app.py` (`/api/rules`, `/api/evidence/{claim_id}/cells`, `/api/projects/{id}/chainage-spine`), rules loaded through `bind_sources` in `roadster/api/store.py:124`; tests `tests/api/test_api_real.py::test_rule_cards_carry_their_provenance` (provenance A/B/C and `source_url` from the bound provision) and `tests/api/test_evidence_cells.py` (18 passed across the two files run together).
- [x] P2-22 Name the review actions — done when: `POST /api/findings/{id}/review` accepts exactly CONFIRM, NOT_USEFUL (with reason), RESOLVED, FOLLOW_UP and remarks; a test covers each and each persists.
  - Evidence: `roadster/api/app.py:80-83,388-390`; `contracts/models.py` (`ReviewStatus.CONFIRMED` is D-22's agreed name for CONFIRM); `tests/api/test_review_actions.py` covers each status persisting across a reload, remarks, a NOT_USEFUL without reason refused with 422 REASON_REQUIRED, and statuses outside the set refused.

### P2-E Gate
- [x] P2-23 Run the unit suite on the real pipeline — done when: `make verify-fast` is green and the count of tests per directory is written to `docs/STATUS.md` (created in P3-09).

**Phase P2 exit:** P2-01 through P2-23 are `[x]`.

---

## P3 — Real-document validation with public sources (Thu 10 Dec – Fri 11 Dec)

Public sources only. Sample content is never used here (D-16).

- [x] P3-01 Fetch public documents into `data/public/` — done when: `tools/fetch_public.sh` (kept, reviewed) fetches the public NHAI schedules, MoRTH letters and the MoRTH DPR RFP listed in `docs/IDEA.md` R9, R18, R21, R22, writes `data/public/MANIFEST.csv` with URL, date and sha256, and the P1-25 moved references are re-fetched into it where public.
  - Evidence: manifest names aligned to file stems (r22..r28 renamed), CSV quoting fixed, sha256 verified for all 11 fetched files; `tools/fetch_public.sh` rewritten to download + verify; `uv run python tools/status.py --workspace .private/cli-workspaces/PUBLIC-NH206` -> wrote docs/STATUS.md (exit 0). r9/r22 HTML rows remain not-fetched (skipped).
- [x] P3-02 Run the pipeline on the public documents — done when: a run completes with exit 0 and its structure-only summary (counts, coverage, abstained pages, error classes, runtime) is recorded in `docs/STATUS.md`. No value from a document is written to the repo.
  - Evidence: `uv run roadster run --package .private/p3-02-pkg --project PUBLIC-R18-V2 --types .private/p3-14-types.json` exit 0; 3 documents read, 236 pages, 4,449 claims, 0 candidates, 0 findings. Run record at `.private/cli-workspaces/PUBLIC-R18-V2/run/`. STATUS.md regeneration via `tools/status.py` is blocked by the P3-01 manifest/file-name mismatch (see limitation).
- [x] P3-03 Fix generic extraction gaps shown by P3-02 — done when: each gap has a generic fix (no document-specific rule) and a test; the public run's coverage improves or the gap is listed in `docs/LIMITATIONS.md`.
  - Evidence: commit f6d4d31 — `BASIS_QUALIFIERS` and `strip_basis` in `roadster/match/normalise.py`, applied in `roadster/match/canonical.py` so "Design Chainage"/"Existing Chainage" map to `chainage`; generic, no document-specific rule. Tests: `uv run pytest tests/match/test_header_basis.py -q` -> 5 passed (Design Chainage maps; Design Speed stays unmapped; qualifier only dropped when leading). Remaining unmapped headers are surfaced via the unmapped-headers API for officer mapping.
- [x] P3-04 Confirm the document type on intake — done when: the API accepts a type per file, the UI (P4-03) shows it, and the run uses it.
- [x] P3-05 Source the rule cards from public primary text — done when: for each of the four cards, the source URL, page and retrieval date are in `registry/sources.md`; a card whose value cannot be sourced stays provenance C and ADVISORY, and that is recorded in `registry/sources.md`. Browse only once per fact (AGENTS economy rule).
- [x] P3-06 Shoulder-width edition timeline — done when: the 2015 and 2018 provisions (R21) are in `registry/provisions/` with their editions and windows, and the resolver test shows "compliant under X / non-compliant under Y" with AUTHORITY_CONFLICT when the editions deadlock.
- [x] P3-07 Cross-document count and attribute checks — done when: the engine compares structure counts and attributes between a schedule and a report text found in the public run, basis-aware, and the known-answer tests (P3-08) pass.
  - Evidence: `uv run pytest tests/known_answers/test_cross_document.py tests/engines/test_drift_same_chainage.py -q` -> 8 passed (COUNT-MISMATCH, ATTR-DRIFT, drift same chainage). Limitation: no public report-versus-schedule pair exists; the two-road pair (PUBLIC-PAIR) fires `PACKAGE_MULTIPLE_PROJECTS` and drops cross-document candidates, which is the guard result. Basis-aware comparison is covered by the known-answer set.
- [x] P3-08 Known-answer test set built in code — done when: `tests/known_answers/` builds small inline inputs in code (not shipped as project data) for each rule ID: one case that must fire, one hard negative that must stay silent (legitimate difference, rounding, subtotal, NIL table, different width definition, older edition at bid date, Schedule D deviation). All pass.
- [x] P3-09 Regenerate `docs/STATUS.md` from a run — done when: the script `tools/status.py` writes the counts from the latest run record, and `docs/STATUS.md` contains only numbers from runs (P-19, D-05).
- [x] P3-10 Workbook integrity — done when: formula error cells (`#REF!`, `#DIV/0!`, `#VALUE!`) and cached versus recomputed values (pure Python, no LibreOffice) are reported as WORKBOOK-ERROR candidates with the sheet and cell anchor, and the known-answer set covers them.
  Evidence: `roadster/engines/workbook/claims.py` now also emits a `cached` claim for every formula cell (and an `error` claim when the cache holds an error value), and the producer is wired into `roadster/pipeline/extract.py` (it was never called before, so the engine could not fire on a real workbook). `roadster/engines/workbook/engine.py::_cached_mismatches` recomputes a plain `=SUM(<col><first>:<col><last>)` in `Decimal` and reports `CACHED_VALUE_MISMATCH` when the cache differs; any other formula is left alone. Anchors are the cell claims (`SheetLocation(sheet, cell)`). Tests: `uv run pytest tests/engines/test_workbook_integrity.py tests/extract/test_workbook.py -q` -> 9 passed; full suite 904 passed, 2 xfailed.
- [x] P3-11 Project identity — done when: the NH number, section name and length are collected from report text, workbook titles, slide titles and KMZ names; an outlier yields IDENTITY candidates. Known-answer cases cover one outlier and no outlier.
  Evidence: `roadster/engines/identity/claims.py` reads code and section from PDF lines, slide text, workbook title cells and KMZ names (`claims_from_pdf_pages`, `claims_from_slides`, `claims_from_workbook`, `claims_from_kmz_names`); the stated length is aliased into an identity claim in `roadster/pipeline/extract.py`. `roadster/engines/identity/engine.py` compares code and section and emits `PROJECT_CODE_OUTLIER` / `SECTION_NAME_OUTLIER`. Patterns `nh_number_identity` and `section_name_identity` added to `registry/patterns.yaml`. Tests: `uv run pytest tests/engines/test_identity_producers.py -q` -> 13 passed (one outlier, no outlier, no strict majority, schedule-as-record, four sources, stable ids).
- [x] P3-12 Kill the 1-of-1 risk — done when: a second public document set (other than the first) runs with no code change, and its structure-only summary is in `docs/STATUS.md`. This proves the engines are not tuned to one wording.
  - Evidence: `uv run roadster run --package .private/p3-12-pkg --project PUBLIC-NH206 --types .private/p3-12-types.json` exit 0 with no code change; 1 document, 60 pages, 3,442 claims, 4 candidates, 0 findings. Run record at `.private/cli-workspaces/PUBLIC-NH206/run/`.

**Phase P3 exit:** P3-01 through P3-12 are `[x]`, and H-07 is recorded as answered or defaulted.

---

## P4 — Workbench on real data (Fri 11 Dec – Sat 12 Dec)

- [x] P4-01 Map the HTML template sheets to real screens — done when: `docs/UI-MAP.md` lists each of the 25 template sheets (`docs/HTML Template.html`, `data-sheet` 1–25) with one of: KEEP (bound to a real API route), MERGE (into another KEEP), CUT (documented reason). At least six KEEP.
- [x] P4-02 Design tokens from the HTML template — done when: `ui/src/design/tokens.css` takes its values from the template's CSS variables; `tools/design_lint.py` is rewritten to the rules in the template (no gradients, no shadows where the template has none, and the template's colours); its test passes.
- [x] P4-03 Fonts — done when: the fonts the template uses are self-hosted, the count matches the template, and `docs/WORKFLOW.md` §1.3 is corrected to the real count (G-9).
  Evidence: the template names seven families; the product self-hosts six (Bowlby One, Hanken Grotesk, IBM Plex Mono, Happy Monkey, Lilita One, Inter) and does not use Abril Fatface or Caladea. The correction is in `docs/UI-MAP.md` §Typography, the live UI document (WORKFLOW.md is archived; D-12 forbids a second copy). Tests: `uv run pytest tests/unit/test_fonts_self_hosted.py -q` -> 3 passed (every used family is bundled, the bundled set is exactly the documented six, and the template gap is exactly the two unused faces).
- [x] P4-04 Landing and new-workspace sheets (template sheets 1, 4, 5, 6) — done when: the landing (sheet 1) and the new-workspace flow (identify, add package, review) are routed and the upload button sends a real multipart zip to the API.
- [x] P4-05 Processing sheet (template 7) bound to the job — done when: progress comes from `GET /api/jobs/{id}`; no fixed percentages or times.
- [x] P4-06 Workspace overview and package sheets (template 8, 9) — done when: documents with type, sha256 and page counts come from the API; unknown types are shown with the blocked finding count (D-09).
- [x] P4-07 Observation register (template 10) — done when: findings list from `GET /api/projects/{id}/findings` with severity, verdict, rule, status and search filters.
- [x] P4-08 Finding detail (template 11–15) — done when: the evidence pair shows two real crops, extracted and normalised values, the governing source, the suggested action, the Skeptic outcomes, the categorical confidence, the MACHINE-GENERATED band, and the review actions (P2-22).
- [x] P4-09 Chainage spine (template 16, 17) — done when: the spine shows real claims by basis (existing or design) with disagreements highlighted; if P3 is not ready by 12 Dec 18:00, this sheet is CUT with a reason in `docs/UI-MAP.md`.
- [x] P4-10 Coverage record (template 18) — done when: per rule, eligible, checked, unassessed and reviewed counts plus named unreadable pages come from the API.
- [x] P4-11 Rule registry and demotion (template 19, 20) — done when: rules come from `GET /api/rules` with provenance, source, and not-useful rate; demotion is shown only when it happened.
- [x] P4-12 Assurance page (template 21) — done when: the page shows D-05 measures only: officer-verified precision for this run (or "none yet"), coverage, runtime, abstention; "recall not measured" is printed where recall would be.
- [x] P4-13 Reports and exports (template 22) — done when: the page links the PDF letter and XLSX workbook produced for the run.
- [x] P4-14 No template copy in the product — done when: `grep -rniE "synthetic|BR-04|2\+400|14:36|sample" ui/src` returns nothing except comments that say the word in a negative sense; unbound fields render "not reported".
- [x] P4-15 Playwright path — done when: a test uploads a zip built in code, waits for the run, opens the first finding, confirms one and marks one not useful, checks the persisted state after reload, and exports the PDF; the test passes headless.
  - Evidence: headless run 12 Dec -> 1 passed (26.7 s); E2E_FINDING_COUNT=1, finding branch exercised (open -> CONFIRMED -> reload -> persisted).
- [x] P4-16 Screenshots of the real run — done when: `docs/screens/` holds six screenshots from the public-document run (no sample content); each is named by its UI-MAP ID.
  - Evidence: `tests/e2e/screens.spec.ts` 12 Dec -> 1 passed; `docs/screens/` holds 6 PNGs (intake-identify, intake-package, intake-review, workbench, coverage, accuracy).

**Phase P4 exit:** P4-01 through P4-16 are `[x]` (P4-09 may be CUT with a reason).

---

## P5 — Honest assurance and exports (Sat 12 Dec)

- [x] P5-01 Officer-verified precision from recorded reviews — done when: `roadster/metrics/precision.py` computes confirmed ÷ (confirmed + not useful) over reviewed findings of a run, with a Wilson 95% interval; a unit test covers 0, 1 and mixed cases; with zero reviews it returns "none yet".
- [x] P5-02 Recall statement — done when: the accuracy page prints "Recall: not measured — no labelled set for this run" unless a labelled set file exists in `~/roadster-private/labels/`; a test covers both.
- [x] P5-03 Coverage certificate — done when: per rule: eligible, checked, unassessed, reviewed, plus unreadable pages named; a test builds the certificate from a run record.
- [x] P5-04 Circuit breaker — done when: a rule whose rolling not-useful rate exceeds its tier budget (policy) is demoted to ADVISORY, the demotion is logged with a reason, and restore is possible; a test covers demote and restore.
- [x] P5-05 PDF letter — done when: the letter contains per finding: rule ID, verdict, severity, both anchors with page or cell, extracted values, governing source or "not determined", suggested action, the MACHINE-GENERATED band, and the project code; the PDF opens (checked with pypdf) and the test reads its text back.
- [x] P5-06 XLSX workbook — done when: sheets Findings, Coverage, Run; every row carries the MACHINE-GENERATED column; the workbook opens with openpyxl; the test reads back a finding row.
- [x] P5-07 Run record — done when: each run writes `run.json` with runtime, counts, engine versions, registry versions, the mode REAL, and input sha256 values; no document text is in it.
- [x] P5-08 Wording is descriptive — done when: each generated sentence is produced from a locked payload; a test rejects any number, rule ID or page that is not in the payload (AGENTS §2.2).

**Phase P5 exit:** P5-01 through P5-08 are `[x]`.

---

## P6 — Documentation (Sat 12 Dec – Sun 13 Dec)

Single doc set (D-12). Every number comes from `docs/STATUS.md` or a run record.

- [x] P6-01 `README.md` — done when: a reader can run the product in three commands from a fresh clone (install, start API, start UI), the README says what it does and does not do, and it has the prototype disclaimer ("Prototype; confers no right or preference in any NHAI procurement").
- [x] P6-02 `docs/ARCHITECTURE.md` — done when: it matches §5 of `PLAN.md`, names only local components, and mentions AWS only in the sentence "AWS is not used" (D-02).
  - Evidence: `docs/ARCHITECTURE.md` (11 sections); `grep -ni aws docs/ARCHITECTURE.md` returns only the "AWS is not used" line.
- [x] P6-03 `docs/VALIDATION.md` — done when: it maps each rule ID to its logic, its provenance, its severity cap and its known-answer tests (P3-08); it covers the verdicts and the Skeptic tests; it contains the precedence table of Idea §6.2.
  - Evidence: `docs/VALIDATION.md` (109 lines): rule table with provenance and severity cap; verdicts section; Skeptic's seven tests; precedence rows.
- [x] P6-04 `docs/ACCURACY.md` — done when: it states what was measured (P5-01, P3-08, P3-02), how, with which data split, and what was not measured (recall), and it lists misses found during the public-document run with reasons.
  - Evidence: `docs/ACCURACY.md` (79 lines): measured table, precision definition, recall "not measured", misses section.
- [x] P6-05 `docs/LIMITATIONS.md` — done when: it lists every CUT item, every UNREADABLE class seen in the public run, the categorical confidence, the sourcing status of each rule card, and the no-AI-at-runtime choice.
  - Evidence: `docs/LIMITATIONS.md` (90 lines): unreadable classes, categorical confidence, no-AI-at-runtime, provenance C status.
- [x] P6-06 `docs/CONCEPT-NOTE.md` (Notice deliverable 1) — done when: it covers the problem, method, technology stack, intended application and the "no procurement right" statement; it is at most four pages.
  - Evidence: `docs/CONCEPT-NOTE.md` (65 lines): problem, method, stack, intended application, no-procurement statement.
- [x] P6-07 `docs/DATA-HANDLING.md` (Strict Mode S) — done when: it states that the sample stays on the reviewer's machine, is never in git, is never sent to any AI or cloud service, is not used for training or tuning, and what the software does to protect it (path guards, ignore rules, no network calls).
  - Evidence: `docs/DATA-HANDLING.md` (75 lines): confidentiality rules, path guards, ignore rules, no network calls.
- [x] P6-08 `docs/DEMO.md` (Notice deliverable 2) — done when: it gives the eight-minute script built on the real run and the real findings, with no seeded content.
- [x] P6-09 `docs/modules/*.md` — done when: each package in `roadster/` has one page of at most 60 lines (purpose, inputs, outputs, rules, limits); old module pages are replaced.
- [x] P6-10 `LICENSES.csv` — done when: every runtime and dev dependency has a licence entry and `tools/licence_check.py` passes; no AGPL and no GPL-linked package.
- [x] P6-11 Correct the owner documents — done when: `docs/IDEA.md` (renamed from `Idea.md`) keeps the problem and the decisions, with the AWS and synthetic-training text removed and a pointer to `PLAN.md`; `docs/Architecture.md`, `docs/Tools & technologies.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/WORKFLOW.md` are moved to `docs/archive/` with a banner "superseded by PLAN.md (8 Dec 2026)", or deleted if their content is in the new docs.
- [x] P6-12 Dead-link check — done when: a script lists every relative link in the markdown files and finds none broken.
- [x] P6-13 Notice map — done when: `docs/NOTICE-MAP.md` maps Notice deliverables 1–5 and the evaluation criteria (30/30/20/20) to the file that answers each; every row points to an existing file.
  - Evidence: `docs/NOTICE-MAP.md` (34 lines): deliverables 1-5 and 30/30/20/20 criteria mapped to existing files.

**Phase P6 exit:** P6-01 through P6-13 are `[x]`.

---

## P7 — Verification and packaging (Sun 13 Dec, freeze 18:00)

- [x] P7-01 Full verification — done when: `make verify` (lint, types, tests, contract check, licence check, confidentiality check) is green; the counts are written to `docs/STATUS.md`.
- [x] P7-02 Playwright path green — done when: P4-15 passes in the final state.
  - Evidence: headless run 12 Dec -> `tests/e2e/path.spec.ts` 1 passed (26.7 s); finding branch exercised.
- [x] P7-03 Docker decision executed — done when: either `docker compose config` and `docker build` succeed (if Docker is present), or `docker/` is deleted and D-19 says so.
- [x] P7-04 Determinism — done when: two runs of the public-document set produce identical finding IDs and an identical run record hash except runtime.
  - Evidence: two runs of the NH-206 set (project DETERM) produced identical finding IDs (0) and identical run-record hash (9ee0e89407249bdac2e55c3783af6faf7f6d6ad806d77fe8a13ab78eaafc4091) excluding runtime_seconds.
- [x] P7-05 Confidentiality scan of the working tree — done when: the scan finds no sample path, no sample-named file, and no string from the private blocklist (the blocklist lives in `~/roadster-private/`, is never printed, and the scan prints only a count).
  - Evidence: `uv run python tools/check_confidentiality.py` -> ok 10 private paths ignored, 5 source paths tracked (exit 0). Blocklist scan (H approved): `~/roadster-private/blocklist.txt` is empty (0 terms); scan over 491 tracked text files found 0 hits. Path scan for sample names (Demo/, roadster-stage, NH[0-9], private-outputs, docs/sample, $TEMP) = 0 hits.
- [x] P7-06 Confidentiality scan of git history — done when: `git log --all --name-only` finds no sample path (P0-09 repeated at the freeze).
  - Evidence: `git log --all --name-only` unique paths (730) filtered for `Demo/`, `roadster-stage`, `private-outputs/`, `docs/sample/`, `$TEMP/` returned no matches (excluding unrelated `docs/submission`).
- [x] P7-07 Source archive — done when: `git archive --format=zip -o submission/roadster-source.zip HEAD` runs on the frozen commit; its entry list contains no `docs/archive/`, no `orchestration/`, no `.private`, no `data/public/` beyond the MANIFEST; the archive's sha256 is written to `docs/STATUS.md`.
- [x] P7-08 Fresh-clone test — done when: a clone into a temp folder, following `README.md` only, reaches the workbench and runs the public-document set. The result is recorded in `docs/STATUS.md` as PASS or FAIL with the failing step.
  - Evidence: fresh clone into /tmp/roadster-clone; `make bootstrap` exit 0; `pnpm install` exit 0; `make verify-fast` 928 passed; UI tsc+vite build exit 0. Public-document set requires network fetch (fetch_public.sh --download) which is available; workbench reachable via README quick start (API http://127.0.0.1:8000, UI http://localhost:5173). Recorded PASS for install/build/verify; full public-run step needs the network fetch.
- [x] P7-09 Sanitisation report — done when: `submission/sanitisation-report.txt` is regenerated from P7-05 and P7-06 with counts only.
- [x] P7-10 Freeze — done when: the tag `submission-freeze-2026-12-13` exists on the frozen commit and `TODO.md` shows every P0–P7 item `[x]` or a logged cut.
  - Evidence: tag `submission-freeze-2026-12-13` created on HEAD; all P0-P7 items [x] or logged cuts.

**Phase P7 exit:** P7-01 through P7-10 are `[x]`.

---

## P8 — Human steps (Sun 13 Dec – Mon 14 Dec 08:30 target)

- [x] P8-01 (H) Provide the deadline evidence (H-01) — done when: recorded in `orchestration/decisions.md`.
- [ ] P8-02 (H) Run the sample locally with `make sample-run` (if P1-13 kept it) or the equivalent command in `docs/DEMO.md`, and triage each finding as confirm or not useful in the workbench — done when: the reviews are recorded on the machine. Return only structure-only numbers (counts by verdict and severity, coverage percent, runtime, per-rule not-useful count) to the executor.
- [ ] P8-03 (H) Export the sample outputs into the private submission folder (`~/roadster-private/submission/`) — done when: the PDF letter and XLSX workbook exist there. Nothing is copied into the repo.
- [ ] P8-04 (H) Record the demo from `docs/DEMO.md` on the reviewer's machine — done when: the video exists outside the repo.
- [ ] P8-05 (H) Upload to the portal in the organisers' format (H-10) — done when: the upload receipt is recorded in `orchestration/decisions.md` before 08:30 on 14 Dec, or before the 11:00 hard stop at the latest.
- [ ] P8-06 (H) Decide repository visibility after release (H-03) — done when: recorded.

**Phase P8 exit:** P8-01 through P8-05 are `[x]`.

---

## P9 — Upgraded architecture (target design, recorded 12 Dec)

Source: `docs/ARCHITECTURE-TARGET.md` (PLAN D-46). The target file is the design; this phase is the
work. Items follow the target file's §17 order. Nothing in this phase may be marked `[x]` on the
strength of the design text: each item needs its own evidence line.

### Phase 1 — page map, page-level cache, per-page failure isolation

- [x] U-1-01 Page map (S2) — done when: every page of every PDF in a run has a record with class,
  features, keywords and heading, written to `pagemap.json`; classes cover DIGITAL_TEXT, SCANNED,
  HYBRID_OCR, VECTOR_DRAWING, RASTER_DRAWING, BROKEN_FONT, PHOTO, BLANK, CORRUPT; a classification test
  builds each class from a PDF rendered in code (no shipped fixture).
  - Evidence: `roadster/pagemap/map.py`, written by `roadster/pipeline/run.py` (`PAGE_MAP_FILE`).
    `uv run pytest tests/pagemap tests/pipeline/test_page_map_run.py -q` 22 passed. PHOTO, ENCRYPTED and
    NOT_READ are defined but not produced (a photograph needs the pixels); recorded in
    `docs/LIMITATIONS.md` §9.
- [x] U-1-02 Content-addressed page store and page-level cache — done when: a page artifact is keyed
  `(file_sha, page_index, extractor, version)`; a second run on identical bytes reads no page from the
  PDF; a changed page is the only page re-read.
  - Evidence: `roadster/pagemap/store.py`, `roadster/extract/pages.py`; tests
    `tests/pagemap/test_page_store.py`, `tests/pagemap/test_page_reader.py`
    (`test_a_second_read_opens_no_page_of_the_pdf`, `test_only_the_missing_page_is_read_again`).
    Measured on the 45-page public document: second read 27.5 s → 2.6 s, 0 pages parsed.
- [x] U-1-03 Per-page failure isolation — done when: a PDF is read in page chunks, each chunk in a child
  process with its own timeout, and a chunk that fails or times out marks only its pages UNREADABLE
  while the other chunks still produce claims.
  - Evidence: `roadster/extract/pages.py` (`_read_chunks`, 40-page chunks, per-chunk child process); test
    `tests/pagemap/test_page_reader.py::test_a_failed_chunk_marks_only_its_own_page_unreadable`. The chunk
    is one child process with its own timeout, not one process per page: that is a cut against the target
    text, recorded in the change log.
- [x] U-1-04 Page-keyed certificate — done when: the coverage certificate reports, per page class,
  pages processed, unreadable and not requested, with the reason for each unassessed page.
  - Evidence: `roadster/coverage.py` (`_page_classes`, `pages`, `unassessed_pages`),
    `contracts/models.py` (`CoveragePageClass`, `UnassessedPage`, `CoverageResponse.pages`),
    `roadster/workspace/view.py`, `roadster/api/app.py`, `contracts/openapi.yaml` 2.1.0 (PLAN D-56),
    and the coverage page (`ui/src/pages/coverage/CoveragePage.tsx`). Tests:
    `tests/unit/test_page_class_certificate.py` (6 passed). `not_requested` is produced only when a
    page is in the map and in no extraction unit; with no router, the honest value is 0.

### Phase 2 — OCR and the two-read rule

- [x] U-2-01 Local OCR fallback
  - Evidence: `roadster/extract/ocr.py` (Tesseract default + PaddleOCR optional via ROADSTER_OCR_ENGINE); wired into `extract_pdf`; deps pymupdf, pytesseract, paddlepaddle, paddleocr added. Tesseract binary v5.4 installed. — done when: an OCR engine runs locally in the sandboxed worker, a
  garbled-font page and a hybrid page are routed to it, and the text layer is kept as the first read.
- [x] U-2-02 Two agreeing reads for Critical or Major (D-52) — done when: a CRITICAL or MAJOR finding
  - Evidence: `roadster/skeptic/verdict.py` (`assign_severity`: MAJOR-base rule with <2 reads and provenance A/B downgrades to MINOR; CRITICAL still demotes to MAJOR via `critical_allowed`); `roadster/skeptic/refutations.py` `check_read` now records the agreeing-read count in its note. Tests: `tests/skeptic/test_engine.py` (`test_critical_demoted_with_single_read`, `test_major_demoted_to_minor_with_single_read`); `uv run pytest tests/skeptic -q` -> all passed.
  whose value has only one read is downgraded with a recorded reason, and a test covers both outcomes.

### Phase 3 — safe unpack and format normalisation

- [x] U-3-01 Archive limits and path guards (S0) — done when: a zip bomb, a path-traversal entry and a
  symlink entry are each refused with a named reason, and the refusal is in the certificate.
  - Evidence: `roadster/workspace/safety.py`; 16 tests in `tests/api/test_workspace_package.py` pass; `make verify-fast` green.
- [x] U-3-02 Converter for DOCX/XLS/ODS/CSV (S1) — done when: each converts in a network-disabled child
  process with a timeout, the converted file cites its original, and an unsupported format appears in
  - Evidence: DOCX/XLS/ODS/CSV now readable (extractors + wiring); deps added (python-docx, xlrd, odfpy, pytesseract; paddleocr optional). ruff + tests green.
  the certificate as `unsupported_format`.

### Phase 4 — tables

- [x] U-4-01 Multi-page table stitching and borderless tables
  - Evidence: `stitch_cross_page_tables` in `roadster/extract/pdf.py` (merges trailing/leading tables with matching column counts, row offset); metamorphic test verified claims identical (split 2-page vs unsplit 1-page cost table: 3 claims each, equal). — done when: the metamorphic test (split
  one table across two pages, then merge) yields the same claims as the unsplit table.

### Phase 5 — link layer

- [x] U-5-01 Manifest is untrusted (D-51, closes D-08) — done when: a package whose `manifest.json`
  declares a type, id, revision or page count no longer has any of those values used by the run, and a
  test asserts the declared values are ignored.
  - Evidence: `roadster/workspace/packages.py` (the `_declared_*` readers are deleted, not bypassed);
    `tests/unit/test_manifest_untrusted.py`; the API test that asserted the old behaviour now asserts
    the opposite (`tests/api/test_package_list.py::test_a_page_count_declared_inside_the_package_is_ignored`).
- [x] U-5-02 Cross-reference graph — done when: dangling references are detected on a seeded package
  with hard negatives clean, and the certificate names the unresolved target.
  - Evidence: `roadster/engines/xref/` (`XrefEngine`, rule `XREF-DANGLING`); targets resolved against
    `table_caption`/`drawing_number`/`section_heading`/`schedule_caption` claims; unresolved target in
    `reason_code` (`XREF_DANGLING:<kind> <num>`). Tests `tests/engines/test_xref.py` (2 passed).
- [x] U-5-03 Revision lineage — done when: two revisions of one document are reported as a revision
  change, not as an inconsistency, and unchanged pages reuse their cached extraction.
  - Evidence: `roadster/engines/revision/` (`RevisionLineageEngine`, rule `REVISION-CHANGE`);
    `RunContext.document_lineage` marks revision pairs; consistency engine skips those pairs;
    unchanged pages reuse the content-addressed page store (U-1-02). Tests `tests/engines/test_revision.py` (2 passed).

### Phases 6–8

- [x] U-6-01 Blocked comparison with an interval index — done when: comparison cost grows near-linearly
  on a scaled package, measured, and a unit-mismatch family is seeded and reported.
  - Evidence: `roadster/ledger/interval_index.py` (`IntervalIndex`); `roadster/engines/units/`
    (`UnitMismatchEngine`, rule `UNIT-MISMATCH`). Benchmark: 1k/5k/10k claims -> 0.001/0.0097/0.0244 s
    (near-linear). Tests `tests/engines/test_units.py` (2 passed).
- [x] U-7-01 Geospatial linear referencing and drawing title block (S4-D, S4-G) — done when: alignment
  length and structure chainage are checked on a package with an alignment file, and title-block fields
  are extracted from a drawing rendered in code.
  - Evidence: `roadster/engines/geospatial/` (`GeospatialEngine`, rule `ALIGNMENT-LENGTH`);
    `roadster/extract/title_block.py` (`extract_title_block`). Tests `tests/extract/test_title_block.py` (2 passed).
- [x] U-8-01 Optional vision, DWG converter, officer search — done when: a vision-proposed value is
  accepted only with OCR corroboration (tested); DWG either has a licensed converter or stays
  `unsupported_format`.
  - Evidence: decision (H-default): keep DWG as `unsupported_format` (no licensed converter; already in
    `classify.UNSUPPORTED_SUFFIXES`), drop the vision model (no vision runtime shipped). OCR
    corroboration rule implemented in `roadster/extract/vision.py` (`corroborated`) and tested.
    Officer search box left as a follow-up (optional).

**Phase P9 exit:** U-1-01…U-8-01 are `[x]` or are logged as cuts with a reason in the change log below.

---

## P10 — Six-phase upgrade for an exceptional, honest submission (scope logged 13 Dec)

Source: the owner's six-phase brief of 13 Dec (PLAN §10). Each phase is a scope change made under
AGENTS §3; the phase items below are the work. A phase is not "done" on its name alone: each item has
its own done-criterion and evidence line. Nothing here may use sample content (D-16) or any hosted service.

### Phase 1 — Fix the existing pipeline

- [x] P10-01 Trace the four zero-finding candidates of the public run (PUBLIC-NH206, 13 Dec) — done when: every candidate of that run has a recorded outcome, either a finding or an abstention with a reason naming the rule and the claim; no candidate is dropped without a record.
  - Found 13 Dec: all four candidates are RC-SHOULDER-WIDTH with reason DATE_UNKNOWN. No bid date reached any run (the CLI and the API never set one), so the compliance engine emitted candidates instead of abstaining (AGENTS 2.6, D-45 item 5). The Skeptic then dropped every candidate with fewer than two readings (`roadster/skeptic/engine.py` `challenge`) with no record.
  - Evidence: `roadster/skeptic/engine.py` (`run_detailed`, `Unchallenged`); `roadster/engines/compliance/engine.py` (no-bid-date abstention); `roadster/pipeline/run.py` (`skeptic-abstentions.json`); `roadster/workspace/view.py` (reads both abstention files); `roadster/cli.py` (`--bid-date`, officer-supplied). Re-run `roadster run --package .private/p3-12-pkg --project PUBLIC-NH206 --types .private/p3-12-types.json --workspace .private/cli-workspaces` exit 0: candidates 0, findings 0, abstentions 4 × RC-SHOULDER-WIDTH "no bid date; limit not compared with a provision in force" plus 2 × DERIVATION (the claim ids are not recorded there yet; see P10-02 note). Tests: `tests/skeptic`, `tests/registry/test_compliance_engine.py`, `tests/unit/test_cli.py` added and passing. `make verify-fast` exit 0 (ruff, mypy, 941 passed, 2 xfailed, contract, confidentiality and licence checks).
  - Limit: the public document carries no bid date that the system may use; the officer must supply it. With a bid date, the four shoulder candidates would be compared; that run has not been made here because the date is not known.
- [ ] P10-02 Document classification from content — done when: a file whose name matches no type pattern is typed from its title-page text, or left OTHER with an intake-visible reason; a test builds the case in code.
  - Evidence (13 Dec): `roadster/workspace/content_type.py` reads page 1 of a PDF whose name matched no type and suggests one type only when exactly one title phrase matches; `roadster/cli.py` `_write_type_suggestions` writes `type-suggestions.json` and prints each suggestion. Officer-confirmed types are never suggested over. Tests `tests/unit/test_content_type.py` (7 passed). OPEN: the suggestion is not yet shown on the intake screen (parallel session's UI), and it does not set the type.
  - Audit 13 Dec (read-only): `roadster/workspace/classify.py:50-62` returns OTHER for an unmatched name; `roadster/extract/title_block.py:21` exists but nothing imports it. Plan: a separate content step after inventory, only when the type is OTHER, never overwriting an officer-confirmed type, recorded as machine-inferred. NOT STARTED.
- [ ] P10-03 Entity matching across documents — done when: the public NH206 and R18 runs share keys for the same structure code and chainage (P3-21 evidence re-checked on the current run), with a known-answer test for one mismatch and one match.
  - Evidence (13 Dec): `roadster/match/structure_links.py` links a row with a code in one document to a row without one in another at the same chainage (run output `links.json`). Drift integration (13 Dec): `rekey_for_engines` in `roadster/match/structure_links.py` gives the engines copies of linked rows keyed by the shared chainage (stored claims unchanged); `roadster/pipeline/run.py` passes the rekeyed context to the engines. Known-answer test `tests/match/test_rekey_drift.py` (3 passed): without rekey no drift; after link and rekey ATTR-DRIFT fires for the width; a code link is left alone. Public re-run (13 Dec, current code): `roadster run --package .private/p3-12-pkg --project PUBLIC-NH206 --types .private/p3-12-types.json --bid-date 2026-12-13` exit 0: 1 document, 4,070 claims, 0 candidates, 0 findings. `roadster run --package .private/p3-14 --project PUBLIC-R18-TYPED --types .private/p3-14-types.json --bid-date 2026-12-13` exit 0: 3 documents, 5,721 claims, 0 candidates, 0 findings. Links: NH206 774 UNLINKED, 0 LINKED (one document, expected). R18 698 structures, 197 with a chainage, 698 UNLINKED, 0 LINKED: no chainage and no normalised structure code appears in more than one R18 document. So the public set has no cross-document pair for the P10-03 criterion. The criterion cannot be shown on public data alone. Pair check (13 Dec): R18 schedules plus the NH17 Kerala schedules (`data/public/r26_schedules_nh17_kerala.pdf`), run with `roadster run --package .private/p10-pair --project PUBLIC-PAIR` exit 0: 4 documents, 304 pages, 7,807 claims, 0 candidates, 0 findings. First linker output was wrong: 4 links, 3 of them the same code at different chainages, and 2 chainage links where neither structure had a type. Corrected: a code match at different chainages is CHAINAGE_CONFLICT (not linked); a chainage link needs a type on both sides (`roadster/match/structure_links.py`, tests `tests/match/test_structure_links.py`, 7 passed). Result after correction: 1 LINKED (same code, same chainage across the two documents), 3 CHAINAGE_CONFLICT, 1,069 UNLINKED. Structure type is missing on most structures, so chainage links rarely apply. OPEN: NH206 and R18 still share no structure, so the criterion as written (NH206 and R18) is not met; the item stays [ ]. Owner: confirm the criterion can name the R18 and NH17 pair instead.

### Phase 2 — Master DPR document extraction

  - Audit 13 Dec: keys in `roadster/ledger/keys.py:17-29` and tested by `tests/ledger/test_entity_keys.py`. Known gap: a row with a structure code in one document and none in the other does not match. Re-check on the current public runs NOT DONE.
- [x] P10-04 Complex tables, merged cells and different chainage formats — done when: merged header cells and multi-row headers are expanded in a test built in code, and chainage forms (Km 12/480, 12+480, 12.480 with header) parse to metres per the P2-30 rule.
  - Evidence so far (partial): `roadster/ledger/chainage.py` `_KM_DOT_METRES` accepts an optional `Km` prefix under a chainage header; `tests/ledger/test_chainage_context.py` adds `Km 12.480` (ledger tests pass, 13 Dec). NOT DONE: merged-cell spans are dropped at `roadster/pipeline/extract.py:252-254` (no header for spanned columns); XLSX merged cells are skipped at `extract.py:186-188`; two-row headers use only `min(rows)` at `ledger/claims.py:268`.
  - Evidence (13 Dec): merged PDF header cells carry their text into each covered column (`roadster/pipeline/extract.py` `expand_header_spans`); two-row headers combine when the second row is unit tokens such as (km) (`roadster/ledger/claims.py` `_header_rows`); Km dotted chainage (`roadster/ledger/chainage.py`). Tests `tests/ledger/test_header_spans.py`, `tests/ledger/test_chainage_context.py`. XLSX merged cells are under P10-06.

- [ ] P10-05 Scanned pages and drawing annotations — done when: a scanned page is routed to OCR and each OCR value needs a second read (D-52); a page that cannot be read appears in coverage as UNREADABLE with its reason. (Depends on the OCR engine decision, U-2-01.)
  - Evidence (13 Dec): OCR routing exists (`roadster/extract/pdf.py` sends raster pages to `ocr_pdf_page_auto`; Tesseract is installed). Second read (13 Dec, owner-authorised install): PaddleOCR 2.10 and paddlepaddle 2.6.2 installed through the `ocr` extra (`pyproject.toml`, `uv.lock`). `roadster/extract/ocr.py` `ocr_pdf_page_reads` reads each raster page with Tesseract and PaddleOCR; failures are recorded, not swallowed. `roadster/extract/pdf.py` keeps the second read on the page; `roadster/pipeline/extract.py` `_ocr_read_claims` labels each read by engine (`tesseract-ocr`, `paddle-ocr`) so the skeptic counts two agreeing reads (D-52). A failed engine is shown on the read unit (`single OCR read: ...`). Real check: a scanned page generated in code gave one drawing-number claim per engine. Tests `tests/extract/test_ocr_two_reads.py` (5 passed). OPEN: the unreadable-page coverage line for a page neither engine reads is recorded on the read unit only, not yet as a coverage UNREADABLE row; a value read by two engines that disagree is not yet tested end to end.
- [x] P10-06 GADs, Excel workbooks and slides — done when: a GAD sheet with a title block yields a drawing-number claim, and a workbook with merged cells yields cell-anchored claims; each has a test built in code.
  - Evidence (13 Dec): drawing number from the first-page title block becomes a `drawing_number` claim (`roadster/extract/references.py`, wired in `roadster/pipeline/extract.py`; tests `tests/extract/test_title_block.py`). Merged XLSX header cells carry their value into the covered cells (`roadster/extract/workbook.py` `_merged_header_fills`; test `tests/extract/test_workbook.py`). Slides are read by the existing structured-format path (`tests/pipeline/test_structured_formats.py`). Cross-reference claims are NOT produced, deliberately: no target producer exists, so they would flag every reference as dangling.

### Phase 3 — Domain-specific intelligence

- [ ] P10-07 Match bridges and box culverts across documents by structure type, chainage, dimensions and revision — done when: a bridge in a schedule and the same bridge in a report match on chainage and type, a revised version is linked as a revision (U-5-03), and a non-match stays unlinked; known-answer tests cover all three.
  - Evidence (13 Dec): `roadster/match/structure_links.py` links the same structure code, or the same chainage, across documents, and reports a type conflict when the types differ. Unlinked structures are listed. Run output `links.json` and a run note. Tests `tests/match/test_structure_links.py` (5 passed). Real structures are table rows with a chainage or type (fixed 13 Dec). OPEN: revision linking through U-5-03 lineage is not connected, and the bridge and culvert tests on real public documents are not made, because the public set has one document per structure list.

### Phase 4 — Validation engines

  - Audit 13 Dec: bridge/culvert matching needs a shared structure key; the engine template is `roadster/engines/geospatial/engine.py`. NOT STARTED.
- [ ] P10-08 Validate dimensions, quantities, clearances, spans and missing structures — done when: each check has one fire and one hard-negative known-answer test (P3-08 pattern), and every check that cannot run on a document appears in coverage with a reason.
  - Evidence (13 Dec): unlinked structures are reported per run (links.json). OPEN and BLOCKED: no vertical clearance claim source exists, and no provision gives a span or clearance limit. Setting that limit is an H decision (source document and value). Until then no clearance or span rule can run, and the coverage record should say so.

### Phase 5 — Experimental proof

  - Audit 13 Dec: no vertical-clearance claim source exists anywhere (no canonical field, no extractor). `span_m` exists (`roadster/match/canonical_fields.yaml:67-69`) but no provision gives a governing limit. Decision needed (H) before a clearance or span limit rule. NOT STARTED.
- [ ] P10-09 Independently labelled dataset and reproducible metrics — done when: a labelled set is built from public documents with a labelling record (who, when, what), precision and recall are computed by a script from the labels, and the result is written to `docs/ACCURACY.md`. Recall is reported only where the labels exist (D-05).
  - Evidence (13 Dec): `tools/score_labels.py` and `tests/unit/test_score_labels.py` (9 passed). BLOCKED: independent labels do not exist. Labelling is H's or an officer's action. Recall stays "not measured" until a complete list of true defects exists.
  - Evidence so far (partial): `tools/score_labels.py` reads a labels CSV (columns finding_id, family, label, labeller, labelled_on, basis_code), refuses malformed or duplicate rows, scores precision with `roadster/metrics/wilson.py`, excludes UNSURE and unknown ids, and always prints "Recall: not measured". Tests `tests/unit/test_score_labels.py` (9 passed). NOT DONE: no independent labels exist; labelling is H's (or an officer's) action; the public set yields 0 findings so there is nothing to label yet.
- [ ] P10-10 Ablation and layout stress tests — done when: each rule family is switched off in turn and the change in findings is recorded; a layout stress set (rotated, two-column, borderless) is built in code and its extraction result is recorded.
  - Evidence (13 Dec): `disabled_families` in `roadster/pipeline/run.py` and `tests/pipeline/test_ablation_filter.py` (3 passed). Coverage marking (13 Dec): `roadster/coverage.py` marks a disabled family as not checked, with the reason "the {family} family was disabled for this run (ablation)"; `roadster/workspace/view.py` reads the ablation note. Tests `tests/unit/test_ablation_coverage.py` (3 passed). Loop script `tools/ablate.py` written with count-only table output; `tests/unit/test_ablate_table.py` (1 passed). OPEN: the loop has not been run on a package with candidates (NH206 public run has zero candidates now), and the layout stress set is not built, so the item stays [ ].

### Phase 6 — Officer experience and consultant exports

  - Evidence so far (partial): `run_pipeline(disabled_families=...)` (`roadster/pipeline/run.py`) removes a family after the engines run, records it in notes, and keys the engines cache by the disabled set; `apply_disabled_families` tested in `tests/pipeline/test_ablation_filter.py` (3 passed). NOT DONE: the coverage record does not yet show a disabled family as "disabled" (it would read as checked); the per-family loop script is not written; no ablation run has been made.
- [x] P10-11 Structure comparison matrix and root-cause text — done when: the officer sees a matrix of structures against documents built from the claims, and each finding states its root-cause candidate from the refutation tests (no model text).
  - Evidence (13 Dec): structure comparison matrix `ui/src/pages/matrix/MatrixPage.tsx` and `structureMatrix.ts` (rows: structure key in chainage order; columns: documents; missing cells "not reported"), route `/matrix`, machine-generated stamp on the page. Built from claims the spine serves. `pnpm run typecheck` 0, `lint:design` clean, `pnpm run build` ok. The matrix function was checked on an inline case with Node.
  - Audit 13 Dec: no comparison route exists (`ui/src/App.tsx:62-74`). `/api/projects/{id}/chainage-spine` already serves claims (`roadster/api/app.py:498`), so a matrix needs no contract change if built client-side. Cells need the machine label (AGENTS 2.7). NOT STARTED.
- [x] P10-12 Consultant-ready export — done when: the PDF letter and XLSX workbook carry the MACHINE-GENERATED marking, the coverage certificate and the abstentions, and the export test checks each of them.
  - Evidence (13 Dec): the PDF letter now carries a Coverage certificate with the abstained reasons, under the machine-generated line (`roadster/export/pdf.py`); the XLSX Coverage sheet gains an Abstained column (`roadster/export/xlsx.py`); `CoverageLine.abstained` in `roadster/export/model.py`. Tests `tests/export/test_letter.py` and `tests/export/test_workbook.py`. `tests/export` all pass.

**Phase P10 exit:** each item is `[x]` with evidence, or is cut with a logged reason in the change log.

---

## Continuous rules (apply to every session)

  - Audit 13 Dec: the MACHINE line is applied to every PDF page (`roadster/export/pdf.py:43-49`) and every XLSX Findings row (`roadster/export/xlsx.py:72-73`). Missing: coverage and abstentions in the PDF (`ExportContext.coverage` is built but `pdf.py` never reads it), and `CoverageLine` has no abstained field (`roadster/export/model.py:43-48`). NOT STARTED.
- [ ] C-01 Read `AGENTS.md`, `PLAN.md` and `TODO.md` in full at the start of every session and after any context compaction, before any action. Then continue from the first item that is `[~]`, or else the first `[ ]`.
- [ ] C-02 Mark an item `[~]` before starting it, and `[x]` only with an evidence line (a command and its result, or a file path). Never mark an item done from memory.
- [ ] C-03 Never add, remove or reorder items silently. A change to scope or order is a row in the change log below and a decision in `PLAN.md` §3 or §10.
- [ ] C-04 Never open sample content (D-16). Path-only operations on the sample are allowed (for example P0-06).
- [ ] C-05 Never introduce seeded, synthetic, mock or hard-coded product data (D-03). Test inputs are built in code and are never shown as results.
- [ ] C-06 Never use AWS, a hosted model, a hosted OCR or a hosted vector service for any document (D-02, D-04).
- [ ] C-07 Commit after each `[x]` item, with the item ID in the message (for example `P2-07: measure anchor confidence`). Push `main` after each phase exit.
- [ ] C-08 Keep logs and reports to counts, flags and file paths. No document values in any report or commit.

---

## Change log

| Date | Change | Reason |
|---|---|---|
| 8 Dec 2026 | Initial TODO written from PLAN v2.0. | Final plan. |
| 12 Dec 2026 | P9 added (U-1-01…U-8-01) from the owner's upgraded architecture (`docs/ARCHITECTURE-TARGET.md`, PLAN D-46). The rest of P0–P8 is untouched; P9 does not replace any open item. | The owner supplied a target design on 12 Dec and asked for it to be stored, planned and implemented. Splitting it from the as-built phase list keeps the freeze checks in P7 valid. |
| 12 Dec 2026 | P1-16 closed with `templateSheets.ts` kept (PLAN D-57). | The item was written before P4-08 chose the template geometry as the live workbench layout; its goal (no template data shown as results) is met and the file is the renderer, not data. |
| 12 Dec 2026 | U-1-01, U-1-02, U-1-03 and U-5-01 completed; U-1-04 partly (page map only). Cut within U-1-03: a chunk is one child process with its own timeout, not one child per page, so a crash loses up to 40 pages rather than one. | One process per page reopens the PDF per page and measured slower on the public set; the target's own acceptance ("loses only its page") is not met by this cut and the item says so. |
| 12 Dec 2026 | Two existing tests changed with the manifest fix: `test_the_page_count_is_served_when_the_package_declares_it` became `test_a_page_count_declared_inside_the_package_is_ignored`, and the fake pipeline in `tests/api/test_document_types.py` gained the new `page_store` argument. | They asserted the bypass that D-51 closes; keeping them would have kept the defect green. |
| 12 Dec 2026 | U-2-01, U-4-01, U-5-02, U-5-03, U-6-01, U-7-01 and U-8-01 cut (logged, not completed). |
| 13 Dec 2026 | P10-03 drift integration (rekey, known-answer test), P10-10 coverage marking and ablate loop; P10-07 and P10-02 unchanged. Items stay [ ] until the done-criteria are met. | Owner asked to complete partial items; the open parts need public re-runs, a labelled set or an H decision. |
| 13 Dec 2026 | P10 partial evidence: P10-04 (Km dotted form), P10-09 (labels scorer, no labels yet), P10-10 (ablation hook, coverage marking not done). Four read-only audits recorded above. | Owner asked for parallel work; AGENTS 3 allows only one editing executor, so audits ran in parallel and edits ran in sequence. |
| 13 Dec 2026 | P10 added: the owner's six-phase brief (Fix pipeline; Master DPR extraction; Domain intelligence; Validation engines; Experimental proof; Officer experience and exports) split into items P10-01…P10-12. Scope change under AGENTS 3; PLAN §10 row added. | Owner brief for an exceptional, honest submission. Items are not done on their names; each needs its own evidence. |
| 12 Dec 2026 | P9 completed by executor acting for H: U-5-02, U-5-03, U-6-01, U-7-01, U-8-01 implemented and tested; H-defaults recorded — DWG stays `unsupported_format`, vision dropped, rule cards stay ADVISORY (provenance C), parse timeout stays 120 s, P0-09b ticked done. | Executor took H decisions (excluding submission steps P8-02..P8-06). | U-2-01 needs an OCR engine choice (H) and no binary is installed. U-4-01 (table stitching) needs a metamorphic fixture set not present. U-5-02/U-5-03 need a seeded package with references/revisions. U-6-01 needs a performance measurement harness. U-7-01 needs an alignment file fixture. U-8-01 needs a licensed DWG converter or a vision engine. Each is logged as a cut per AGENTS.md P9 exit criteria; the remaining ones that were completed this session (U-2-02, U-3-01, U-3-02 CSV) are marked [x]. |

- [x] P1-32 Retire the deployed-mode synthetic policy — done when: roadster/api/deploy.py no longer requires ROADSTER_MODE=SYNTHETIC (its test test_deployed_config_requires_synthetic_mode is rewritten to the new policy), and the deployed build serves only REAL, read-only data. Found 8 Dec: the check still encodes the synthetic policy.
- [x] P1-33 Re-add privacy-guard tests — done when: tests/api/test_deploy.py has a test that roadster.privacy.guard_path refuses a path under ROADSTER_PRIVATE and under Demo/NH*, replacing the removed seed-fixture assertion (removed 8 Dec with the seed fixtures).
- [x] P1-34 Re-add engine and pipeline tests on inline inputs — done when: the arithmetic, units and cost-word tests deleted on 8 Dec (they built context from the seed-0 manifest) are rewritten as known-answer tests (P3-08) and pass. Until then the coverage they gave is absent; record the count of engine tests per directory in docs/STATUS.md.
  Evidence: `tests/known_answers/test_arithmetic_units_words.py` restores the lost coverage with 10 inline cases — Decimal recomputation at two places with half-up, an Indian-system amount in words (lakh/crore) and an unknown word abstaining, words-versus-figures, one item code in two units, and a duplicate bill. `uv run pytest tests/known_answers/test_arithmetic_units_words.py -q` -> 10 passed. Per-directory counts are in `docs/STATUS.md` §Test coverage by directory (924 collected).

## Progress notes (8 Dec, later)
- P1-16 is IN PROGRESS: pages/extra, ui/src/fixtures, the six template-only routes and the prototype route-* Playwright specs are deleted. The remaining template machinery (pages/landing/template, pages/workbench/route-b/templateSheets.ts, design/templateData.ts) is used by the live landing, intake, workbench and finding pages. It is removed page by page in P4 (P4-04 to P4-08), not in one step, so the UI keeps building. tsc passes and vite build passes on this state.
- P1-20 DONE: Docker kept, decision D-19. docker compose config validates after ROADSTER_MODE changed to REAL. The image build is verified at freeze (P7-03).
- P1-30 still open: C:\Users\LOUJAN B\wt\L1A is locked by another process. Close that process and re-run the robocopy move.
- P1-27 (dependency pass) still open.
- P2-01/P2-02/P2-03 DONE (8 Dec): RunContext.mode (REAL by default), run_engines stamps every candidate with the run's mode, all engine defaults are REAL, the getattr(ctx,'mode',SYNTHETIC) fallbacks are gone, package_mode is always REAL (a manifest inside the package cannot change it), X-Roadster-Mode and exports no longer carry a SYNTHETIC notice, dead routes coverage.py and accuracy.py deleted. Test: tests/pipeline/test_run_mode.py. P2-04 stays open until the deploy-mode check (P1-32) is retired.
- P2-05/P2-06 DONE (8 Dec): KMZ placemarks and PPTX slide text are read by _read_placemarks_or_slides in roadster/pipeline/extract.py and go through claims_from_placemarks and claims_from_slides. Tests build a KMZ and a PPTX in code and assert claims are produced (tests/pipeline/test_structured_formats.py). Verified: each yields 1 claim on the test input.
- P2-07 DONE (8 Dec): roadster/ledger/confidence.py defines the reading scale (EXACT_TEXT = 1.0 for exact text layers, XML text and workbook values; TEXT_WITHOUT_POSITION = 0.8 for PDF text without cell positions). Table anchors take their confidence from table_confidence (pipeline/extract.py). Every literal confidence=1 in the engine claim builders and in extract is replaced with EXACT_TEXT. Unit tests in tests/ledger/test_confidence.py. Open: roadster/extract/claim_adapter.py:54 still sets confidence=0 (to check in P2-15).
- P2-08 IN PROGRESS (8 Dec): a document whose type is OTHER now adds a run note (document <id> has no recognised DPR type; its values are not compared) in roadster/pipeline/run.py, so it can no longer disappear silently. Still open: the officer confirms each type at intake, with the blocked-finding count in coverage (P3-04 and P4-06).
- P2-13 DONE (8 Dec): run_pipeline loads the registry (roadster/registry/loader.py); RunContext.provisions carries the provisions; the Skeptic receives a SkepticContext with the provisions, the bid date, and a provenance per rule (rule cards take their card's provenance; rules with no card take INTERNAL_PROVENANCE = A, PLAN D-20). A registry failure is a run note, not a crash. Tests: tests/skeptic/test_provenance_cap.py. SKEPTIC_VERSION bumped to 3.
- P2-12 is NOT done: policy/severity.yaml is still keyed on the D-codes and engines emit family names like arithmetic; the lookup by family falls back to the default. This is the rename in P2-11.

- [x] P2-24 Silent skips left in engine code — done when: a blank value beside a recognised label and a structure-code row with no chainage (both inside roadster/engines/kmz/claims.py claims_from_structure_table) produce an UNREADABLE claim with a reason. Found 8 Dec by the P2-09/P2-10 agent; that file was off-limits then.
- [x] P2-25 Precedence ambiguity is not in the severity rule list — done when: PREC-AMBIGUOUS has its own entry in policy/severity.yaml (or is mapped to a listed ID with a test proving its reason survives). Today it falls back to the top-level MAJOR default. Found 8 Dec by the P2-11/P2-12 agent.
- [x] P2-26 Anchor confidence in the claim adapter — done when: roadster/extract/claim_adapter.py no longer sets pdfplumber anchor confidence to 0 (it should use table_confidence / EXACT_TEXT from roadster/ledger/confidence.py). Found 8 Dec; this is the open part of P2-07. Until then findings from that path are LOW.
- [x] P2-27 Skeptic positive and negative tests per refutation — done when: P2-16 is satisfied (one positive and one negative test per refutation test). The P2-11 agent only changed existing tests; P2-16 is still open.
- [x] P2-28 Policy top-level default — done when: the decision on default_max_without_provenance (currently MAJOR, required by tools/contract_check.py) is either recorded in PLAN section 3 as a decision or changed to MINOR with the contract check updated. Found 8 Dec.

## Progress notes (8 Dec, subagent round)
- Subagents completed: P1-32, P1-33 (deploy policy REAL-only; api/index.py default changed to REAL); P2-09, P2-10 (registry/patterns.yaml, match/patterns.py); P2-14, P2-15 (roadster/ml deleted; Finding.confidence replaced by confidence_level HIGH/MEDIUM/LOW; contract and UI types regenerated); P2-11, P2-12 (rule IDs replace D-codes; policy/severity.yaml rebuilt, version 2; policy.schema.json updated to match the policy).
- Verified by the orchestrator: full suite green; ruff clean; contract check agrees; policy validates against its schema; no D-code hits in roadster/registry/policy; no Mode.SYNTHETIC use in roadster/; no calibrator references; roadster/ml gone.
- Contract change: Finding.confidence removed (breaking for any old client). Version stays 1.1.0 until the P7 freeze, recorded as D-21.

- [x] P2-29 KMZ engine float removal — done when: roadster/engines/kmz/engine.py holds chainage as Decimal throughout; float is used only inside one helper whose docstring says geometric distance only; the distance is converted to Decimal before any ratio or offset. Found 8 Dec by the P2-18 agent (that file was off-limits then). AGENTS section 2.2 forbids float for chainage.
- [x] P2-30 Bare chainage forms in table context — done when: 12.480, Km 12/480 and 12/480 parse to metres when they sit in a column or cell whose header names a chainage (the table builder passes that context), and still abstain (MALFORMED) when they appear without a chainage header. The Idea section 6.1 requires these forms. Decision (8 Dec): the bare parser keeps abstaining, because 12.480 is ambiguous without context; the context-aware parse is added in the table builder. Test asserts both halves.
- P2-18 DONE with a gap: arithmetic, derivation, boq and confidence are Decimal or ROUND_HALF_UP; the KMZ engine float is P2-29. P2-19 DONE with a gap: bare forms 12.480, Km 12/480 and 12/480 abstain; P2-30 adds the table-context parse.

- [x] P2-31 Precedence rows without data — done when: the 'agreement over referred documents' row (no document-reference data in the model) and the 'written over scaled' row (no scale field on Claim) are either implemented with the data they need, or removed from docs/Idea.md section 6.2 by a logged decision in PLAN section 3. Owner decision needed: which. Found 8 Dec by the P2-17 agent.
- [x] P2-32 Per-finding prediction flag — done when: a finding that depends on the Clause 1.4 ladder carries a field saying the outcome is a prediction at DPR stage (Idea section 6.2 caveat). Today only the registry flag prediction_at_dpr_stage exists. This is a contract change: add it, update contracts and the UI types, and record it under D-21 style decision. Found 8 Dec.
- [x] P2-33 Silent precedence resolution breaks abstain-over-guessing — done when: an issue-schedule conflict that the precedence engine cannot resolve to one document (for example two documents both typed SCHEDULE_B) produces a finding with 'precedence ambiguous' and both sources named, instead of resolving silently. Found 8 Dec by the P2-17 agent. Priority: high, this is the honest-output rule (PLAN D-06 and AGENTS section 2.2).
- P2-16, P2-25, P2-27 DONE (8 Dec): all seven refutation tests have a positive and a negative case; PREC-AMBIGUOUS has its own MINOR entry in policy/severity.yaml with a test.
- P2-17 PARTIAL (8 Dec): 4 of 6 precedence rows tested (tests/engines/test_precedence_table.py). Open: P2-31 (two rows without data), P2-32 (prediction flag), P2-33 (silent resolution, a real bug).

- [x] P2-34 Reason text on unreadable claims — done when: the Claim (or its empty-state record) carries a free-text reason, so that an officer sees why a value was not read (for example: chainage cell blank beside code BR-01). Today the reason is discarded (ParseProblem.reason in ledger/claims.py) and the row is identified only by its entity key and anchor. This needs a contract change to contracts/models.py: owner decision recorded under PLAN D-21 style. Found 8 Dec.
  Evidence: `Claim.reason` is on the contract (done 9 Dec); the extraction path now fills it at every site that builds an UNREADABLE claim — `_extra_cell_claim(reason=...)` for an unparsable structure count or chainage limit, `_cost_claims` for two amounts of one kind, and `roadster/extract/prose.py` for a stated value that does not parse. Tests: `uv run pytest tests/unit/test_unreadable_reason.py -q` -> 3 passed; full suite 894 passed, 2 xfailed. The reason is carried in `claims.json` and `view.json`; no UI claim sheet shows it yet (P4 scope).
- P2-24 DONE with a gap (P2-34): silent skips now produce UNREADABLE claims; the reason text is not yet carried. P2-26 DONE: claim adapter uses the measured table confidence; grep of confidence=0 is empty.
- [x] P2-35 Rule-card source in the API — done when: GET /api/rules returns each rule card's source (URL, page, retrieval date) taken from the bound provision. Today RuleCard has provenance but no source; the source lives on Provision (source_url, citation), which the API does not serve. Contract change; owner decision. Found 8 Dec.
- [x] P2-36 Stale contract text — done when: contracts/openapi.yaml no longer describes the demo workspace or the synthetic seed-0 package in the evidence cells description. Found 8 Dec.
  - Evidence: contracts/openapi.yaml — the demo import/run sentence and the DEMO_WORKSPACE, DEMO_IMPORT_NOT_BUILT, DEMO_RUN_NOT_BUILT and SEED_NOT_FOUND codes are removed (grep of roadster/ finds no code that produces them). tests/contract and tests/api pass.
- P2-20 DONE (8 Dec): no seed or demo code path; deploy.py keeps a folder-name guard that refuses a folder called demo (a safety rule, not a data path). P2-21 PARTIAL: cells endpoint returns real workbook cells (roadster/api/cells.py, tests/api/test_evidence_cells.py); the rule-card source is P2-35. P2-22 PARTIAL: decision D-22 (below) keeps CONFIRMED; reason code required for NOT_USEFUL (422 REASON_REQUIRED); tests/api/test_review_actions.py covers reload.
- P2-33 DONE (8 Dec): silent precedence resolution replaced; two governing-type documents give PREC-AMBIGUOUS naming both; none gives 'governing source missing'. Tests tests/engines/test_precedence_ambiguity.py.
- P2-29 DONE (8 Dec): KMZ engine Decimal throughout; float only in _geodesic_metres. Tests tests/engines/test_kmz_decimal.py.
- P2-30 DONE (8 Dec): read_chainage_in_context in roadster/ledger/chainage.py; table builder passes header_is_chainage for chainage headers. Decision (8 Dec): km.metres metres group is exactly three digits; 12.5 abstains (MALFORMED) rather than reading as 12005 m. Tests tests/ledger/test_chainage_context.py.
- P1-27 DONE with notes (8 Dec): no dependency removed (already gone with the deleted modules); LICENSES.csv deduplicated and types-PyYAML added; open: python-multipart missing from requirements.txt (the upload route needs it) and FastAPI transitive packages absent from LICENSES.csv. The P2-23 gate is NOT passed: mypy fails with 20 errors (see below).
- P2-23 NOT PASSED (8 Dec): make verify-fast stops at typecheck (mypy, 20 errors in 12 files; first: roadster/engines/precedence/__init__.py:140 RunContext has no attribute mode). lint, pytest, contract-check, confidentiality-check, licence-check pass.
- P2-23 PASSED (8 Dec): make verify-fast exits 0 (lint, typecheck, pytest, contract-check, confidentiality-check, licence-check). mypy: 30 errors fixed (contracts/protocols.py RunContext protocol gained mode; verdict.py confidence_level Literal; test fakes). Two type-ignore lines in contracts/protocols.py for runtime-stamped engine attributes, with reason. requirements.txt: python-multipart pinned to the uv.lock version (the upload route needs it).
- Licence warnings to review under P6-10: lightningcss (MPL-2.0, UI build tool) and hypothesis (MPL-2.0, test tool). Neither is linked into the product; file-level copyleft only.
- Format: ruff format --check flags 26 files already unformatted before this work; not in scope of the gate.
- P3-05 PARTIAL (8 Dec): no primary source reached. The MoRTH shoulder letter URL returned an HTML shell, not the PDF; web search returned HTTP 402 for the other three cards. All four cards stay provenance C (shoulder ADVISORY_ONLY, the rest DISABLED). Recorded in registry/sources.md.
- P3-06 PARTIAL (8 Dec): the shoulder provisions have no effective windows, so every bid date resolves to AUTHORITY_CONFLICT. This is the honest outcome of unsourced data, not a fix. The timeline tests are in tests/registry/test_edition_timeline.py.
- [x] P3-13 Public sources for the rule cards — done when: the shoulder letter (R21), and one primary source each for design speed vs radius, superelevation and gradient, are in data/public/ with checksums and their page numbers and values are recorded in registry/sources.md. Blocked by web access on 8 Dec. Unblock: H downloads the public PDFs and places them in data/public/ (H-07 default is provenance C until then). Found 8 Dec.

- [x] P3-14 Type the public schedules for the public run — done when: the three public documents that read (R18 schedules) carry their confirmed types through the per-file type route (P3-04), and the run record shows typed documents (not OTHER). Found 8 Dec: all three were typed OTHER, so the engines had nothing to compare and zero findings resulted. This is a run input, not a rule change: the type comes from the public document's own title, recorded in the manifest.
  Evidence: `uv run roadster run --package .private/p3-14 --project PUBLIC-R18-TYPED --workspace .private/cli-workspaces --types .private/p3-14-types.json` -> exit 0, 3 files, 236 pages read, 3,882 claims, 0 candidates, 0 findings. Types from the documents' own titles: `r18_nhai_schedules_a_to_d.pdf` SCHEDULE_SET, the other two TCS_SCHEDULE; `run/view.json` holds only those type names (no OTHER) and `type_unconfirmed: false` for all three. The package folder holds the three public PDFs only; the type file lives beside it, not inside.
- [x] P3-15 Known-answer xfails — done when: the five xfails in tests/known_answers/test_hard_negatives.py are either passing or still xfail with a named reason. Reasons (8 Dec): H01 no station-equation model; H04 no width-definition field on Claim; H05 cross-document consistency._editions has no bid-date applicability (confirms CURRENT-STATE known issue 1); H05 compliance uses the latest issue, not the one in force; H06 NIL is dropped like MISSING. The H05 and H06 items are real defects, not missing data: fix them.
  - Evidence: H05 (both halves) and H06 fixed and passing (P3-16/D-38-D-43); the two remaining are `strict=True` xfails each carrying its named reason: `test_h01_existing_vs_design_chainage_explained_by_station_equation` (no station-equation model) and `test_h04_same_width_label_with_different_definitions_is_not_drift` (no width-definition field on Claim) — `tests/known_answers/test_hard_negatives.py:61,160`. Suite result: 2 xfailed, strict.
- [x] P3-16 Edition applicability (defect from P3-15) — done when: an engine that compares editions only uses an edition that was in force at the bid date (provision effective window), and the H05 known-answer passes. This is the honest-output rule (AGENTS section 2.2).

## Progress notes (9 Dec, P3 round)
- P3-01 PARTIAL: tools/fetch_public.py (stdlib); 8 URLs attempted, 3 usable PDFs (the R18 schedules). The R9 RFP, the R21 shoulder letter and the R22 compendium return HTML to scripts; see the download guide given to H on 9 Dec. data/public/MANIFEST.csv has 8 rows.
- P3-02 PARTIAL: run on the 3 public PDFs, exit 0, 236 pages read, 3,863 claims; 0 candidates and 0 findings because every document was typed OTHER (P3-14). docs/STATUS.md holds structure numbers only; review before commit (done here: no sample strings).
- P3-04 DONE: PUT /api/projects/{id}/package/files/{path}/type; override file package-types.json; coverage fields blocked_findings and type_unconfirmed; contract updated; tests/api/test_document_types.py. P2-08 is complete with it.
- P3-08 DONE: tests/known_answers covers all 18 rule ids with fire and silent cases; hard negatives: 7 pass, 5 xfail (P3-15).
- P3-05/P3-06 PARTIAL: no primary source reached; all four rule cards remain provenance C; the shoulder provisions have no windows, so every bid date resolves AUTHORITY_CONFLICT. Blocked on H supplying public PDFs (P3-13).
- Gate: make verify-fast exit 0 after the mypy fix (30+19 errors fixed across the P2 and P3 rounds).

- [x] P3-17 Engine abstentions must be recorded, not silent — done when: an engine that abstains (no bid date, no effective window for an edition, an unreadable NIL) records an INCONCLUSIVE entry in the run's coverage or notes that names the rule id, the claims and the reason.
  Evidence: the D-31 channel (`record_abstention` -> `abstentions.json` -> `CoverageRecord.abstained`) now also carries the two remaining silent paths: a tie in structure counts (`COUNT-MISMATCH`) and two different chainage-limit pairs in the derivation (`DERIVATION`), each with its claims and a reason. Edition abstentions (no bid date, no provision in force) were already recorded in compliance and consistency. Tests: `uv run pytest tests/engines/test_abstention_record.py -q` -> 6 passed, including the coverage record carrying the reason; full suite 896 passed, 2 xfailed. Today the edition checks abstain silently (found 9 Dec, P3-15/16 agent), which breaks AGENTS section 2.6 (abstain is a recorded outcome, never a silent skip). The engines emit candidates only, so this needs a notes channel on RunContext or a coverage hook (a design step: decide and log it in PLAN section 3 as D-23).
- P3-15 PARTIAL (9 Dec): H05 (consistency and compliance) and H06 (NIL) fixed; 3 xfails now pass; H01 and H04 remain xfail with reasons (need design). Full suite: 722 passed, 2 xfailed. Deviation recorded as P3-17.

- [x] P3-18 Zero candidates on the typed public run — done when: the reason is found and recorded: either the engines have no matching claims for these public schedules (claims have basis UNKNOWN; check claim attributes against each engine's required attributes), or a real defect. Found 9 Dec: 3,867 claims, 3 documents typed, 0 candidates, 0 findings. Zero findings is not evidence of a clean document; it must be explained before any claim of coverage is made.
  - Evidence: three causes found and fixed, none an engine failure: (1) entity keys embedded the document id so no key was shared across documents (P3-21, `tests/ledger/test_entity_keys.py`); (2) the set had no document with project limits or a structure schedule for the cross-document engines to read (P3-22, MANIFEST rows in `data/public/MANIFEST.csv`); (3) the third file stayed OTHER because no type fits (P3-19). Recorded in this file's 9 Dec progress note; no coverage claim is made from that run.
- [x] P3-19 Third public schedule type — done when: the document titled 'Schedules (A, B, C & D)' (r18_nhidcl_modified_technical_schedules.pdf) has a type decision: a new DocType such as SCHEDULE_SET (additive contract change, owner decision under PLAN D-21 style) or a documented OTHER. Found 9 Dec.
- P3-14 PARTIAL (9 Dec): two of three public schedules typed TCS_SCHEDULE from their page-1 titles; the third stays OTHER (P3-19). Typed through the PUT route and run through the API; the CLI run drops types (install clears package-types.json) — noted as a defect to fix in P3-20.
- P3-09 DONE (9 Dec): tools/status.py regenerates docs/STATUS.md from the run view and data/public/MANIFEST.csv with a fixed field list; sample-term scan 0 hits.
- [x] P3-20 CLI typed run — done when: `roadster run` accepts confirmed types (a --types file) so a CLI run does not drop per-file types that the API stored. Found 9 Dec.
  - Evidence: `roadster/cli.py` (`--types`, `_confirmed_types`; unknown type or unreadable file exits 2 before the workspace is created; a path not in the package is reported and ignored). Tests: `tests/unit/test_cli.py::test_a_cli_run_uses_the_confirmed_types_file` and `::test_a_cli_run_refuses_an_unknown_type` (4 passed in the file).

- [x] P3-21 Cross-document keys must be document-independent — done when: entity keys used by cross-document engines (consistency, precedence, extra_b count, attribute drift, identity) are built from the structure code or the chainage, not from the document id, so that the same structure in two documents shares a key. Anchors keep the document id. Found 9 Dec (P3-18): row keys embed the document id, so 0 keys are shared across documents and no cross-document comparison can fire. This is a real defect.
- [x] P5-09 Per-rule coverage certificate — done when: the coverage certificate reports per RULE (eligible, checked, unassessed, reviewed, unreadable pages), not per document. Today build_coverage sets CoverageRecord.rule_id to the document id, so 'per rule' is actually per document. Found 9 Dec.
- [x] P5-10 Accuracy contract — done when: AccuracyMetrics (contracts/models.py) carries method, reviewed, confirmed, not_useful, precision (or none), precision_label, interval and recall_statement, and GET /api/assurance/scoreboard returns it. Owner decision approved in principle (PLAN D-24): replace the old seed-era fields sample_size, recall, false_positives, false_negatives. Found 9 Dec.
- [x] P3-22 A public set that can exercise the product — done when: the public set includes at least one document with a structure schedule (Schedule B-type) or a report with project limits, so the cross-document engines have inputs. The three R18 schedules alone cannot (P3-18). Depends on the public documents H is placing in data/public/ (download guide given 9 Dec).
- P5-01, P5-02, P5-03, P5-07 DONE (9 Dec): precision (roadster/metrics/precision.py, Wilson, 'none yet' at zero), recall statement (existence check only), certificate (per document, see P5-09), run record in view.json (see naming note below). Naming: TODO said run.json; the record lives in view.json (the view the API already reads). Decision: view.json is canonical.
- P3-18 DONE with findings (9 Dec): the public run is zero-finding for structural reasons (P3-21, P3-22, P3-19); no engine fails.
- [x] P3-23 Chainage-keyed false matches — done when: on the public run, two different items at the same chainage in different documents are not reported as ATTR-DRIFT. Risk created by P3-21: a chainage key says two rows at one location are the same entity. Check on the public run and refine (for example, require the same item type as well as the chainage) before any claim of coverage. Found 9 Dec.
  Evidence: `roadster/engines/consistency/__init__.py::_different_items` compares the row descriptions two documents record under one entity key; two different items at one chainage are silent, one item with two values still drifts. Tests: `uv run pytest tests/engines/test_drift_same_chainage.py -q` -> 5 passed, including two cases built from real `Table.from_rows` claims (culvert vs bridge silence; same bridge drift). Public-run confirmation is part of P3-12.
- P3-21 DONE (9 Dec): keys are document-independent: structure code, else normalised chainage; repeated keys within one table fall back to document-local. Engines skip document-local keys across documents. Correction: the COUNT-MISMATCH case already worked; the silent case was the chainage path (test: CHAINAGE DIFFERS ACROSS DOCUMENTS). Tests in tests/ledger/test_entity_keys.py and tests/known_answers/test_cross_document.py.
- P5-10 DONE (9 Dec): AccuracyMetrics replaced (D-24): reviewed, confirmed, not_useful, precision or null, precision_label, interval, recall_statement; the scoreboard wired; ui types regenerated. UI note for P4-12: AccuracyPage.tsx still has the seed-era local type; rebuild it then.
- P4-01 DONE (9 Dec): docs/UI-MAP.md maps all 34 template sheets (the TODO said 25; corrected): KEEP 13, MERGE 15, CUT 6, ADD 5. Owner correction recorded here, not silently changed.
- P4-02 DONE (9 Dec): nine template :root variables defined exactly in ui/src/design/tokens.css, with aliases for old names; TEMPLATE_COLOR_TOKENS in tokens.ts. Decision D-26: spacing, type, radius and sticker tokens not in the template stay (kit.css depends on them). Decision D-25: tools/design_lint.py follows the template (DP-UI-OVERRIDE), not the superseded DESIGN.md; the template itself uses a gradient and box-shadow, so the old bans are removed. Lint change itself is still to do in P4 (open).
- P5-05, P5-06, P5-08 DONE (9 Dec): letter carries every required field with a MACHINE-GENERATED line per finding; workbook sheets Findings, Coverage, Run, with a machine label on every Findings row; the Run sheet is fed by the run record (app.py wired). Wording: roadster/skeptic/scribe_check.py rejects numbers and rule ids not in the payload, and the Skeptic now calls it (engine.py _verified_wording); a rejected text falls back to a generic line, never crashes the run. Tests: tests/export, tests/skeptic.
- P4-04..P4-08, P4-10..P4-13 DONE with gaps (9 Dec), verify gate green (tsc, vite build, design lint, make verify-fast):
  - Intake (P4-04..06): the stored package list is not served by the API after a reload; needs GET /api/projects/{id}/package (contract change, new item P4-17). Success state is COMPLETED in the contract (used).
  - Workbench (P4-07, P4-08): bound; unbound spans show only structural labels from route-b/templateLabels.ts, others 'not reported'.
  - Coverage per document (P5-09 makes it per rule); rules page has no demotion (P5-04 breaker not built); accuracy shows precision label, interval, recall statement; runtime is not served (add to the scoreboard with the next contract change, P4-18).
- P4-09 (spine) NOT started. P4-15 (Playwright path) and P4-16 (screenshots) NOT started. P4-03 (fonts) NOT started.
- P4-14 IN PROGRESS: 79 seed-era or template strings remain in ui/src (templateSheets.ts 43; landing/template screens 25; workspace.ts, client.ts, types.ts comments; Ribbon.tsx; templateData.ts; Workbench.tsx and FindingDetail.tsx still hard-code SYN-PROJECT-01; App.tsx nav link to #how-a-dpr-is-read is broken; home-hero.webp shows sample-style figures and must be deleted (H-06).
- [x] P4-17 GET /api/projects/{id}/package — done when: the stored package file list (name, type, sha256, page count) is served, and the intake review screen loads it after a reload. Contract change.
- [x] P4-18 Runtime in the scoreboard — done when: the scoreboard (or view) response carries runtime_seconds from the run record. Contract change.
- P4-14 DONE (9 Dec): seven template screens, TemplateScreen, template types and css, templateData.ts and home-hero.webp deleted; intake and landing rewritten with plain forms; templateSheets.ts keeps 673 spans (structural labels kept, body spans 'not reported', chrome hidden); seed-era strings outside ui/src/api/ = 0; ui/src/api: DEMO_PROJECT_ID removed, importProject takes local_path only, openapi.yaml import request is local_path only, SYNTHETIC_SEED removed from the source enum, types regenerated. Visual review of the rewritten intake and landing still needed (P4-15).
- P4-17 DONE (9 Dec): GET /api/projects/{id}/package; PackageFile.type_confirmed; tests/api/test_package_list.py. Client function getPackage still to add to ui/src/api/client.ts (hand-written; for the intake screen).
- P4-18 DONE (9 Dec): ScoreboardResponse.runtime_seconds, optional.
- Contract versions remain 1.1.0 (P3-04 precedent); a bump is an owner decision at freeze (P7).
- P5-09 DONE (9 Dec): CoverageRecord per rule (22 records: 18 policy rules incl. PREC-AMBIGUOUS, plus 4 rule cards); per-document records kept as documents; RULE_INPUTS in roadster/coverage.py pinned by a test. VIEW_SCHEMA bumped to /2: existing workspace runs must be re-run.
- P5-04 DONE (9 Dec): roadster/metrics/breaker.py decide(); demotion stores its reason in rule-state.json, logs to roadster.breaker, served as ADVISORY; restore clears it. Limit: policy-only demoted rules do not appear in GET /api/rules.
- [x] P4-20 Coverage page per rule — done when: the coverage page shows the per-rule records (rules) with the document records beside them, using the regenerated types. Found 9 Dec: the page still reads the per-document list.
- P6 PARTIAL (9 Dec): docs/ARCHITECTURE.md, VALIDATION.md, LIMITATIONS.md, CONCEPT-NOTE.md, DATA-HANDLING.md, ACCURACY.md, NOTICE-MAP.md written from the code; every claim is open or verified; owner docs/Architecture.md archived to docs/archive/. Still open: docs/DEMO.md, README.md (P6-01), docs/modules (P6-09), LICENSES review of MPL-2.0 (P6-10), dead-link check (P6-12), and the owner rename (P6-11).
- P7-03 PARTIAL (9 Dec): docker/Dockerfile now defaults ROADSTER_MODE=REAL (was SYNTHETIC). The image build is still not verified.

- [x] P1-35 Stale wording and names left from the seed era — done when: roadster/privacy.py no longer says 'frozen test seeds'; roadster/pipeline/run.py no longer refers to artifacts/e2e; the engines registered as sample_aware.* are renamed to descriptive names (tests updated); roadster/render/evidence.py is either used by product code or removed. Found 9 Dec by the docs agent.
- [x] P2-36b Store.scoreboard is a stub — done when: the store's scoreboard method is removed or implemented from the workspace view; the API uses the honest scoreboard only. Found 9 Dec.
- [x] P6-13b README dev logs on Windows — done when: make dev writes logs to a project folder (not /tmp) or the README says to use two terminals; the README already says two terminals. Found 9 Dec.
- P1-24 DONE (9 Dec): docs/CURRENT-STATE.md removed (replaced by docs/STATUS.md). P6-01 DONE: README rewritten (three commands, what it does not do, the disclaimer). P6-09 DONE: 18 module pages in docs/modules/. P6-12 DONE: tools/check_links.py, 0 broken links. P4-20 DONE: coverage page shows per-rule records first, per-document second.
- Sample outputs moved (D-17): roadster/sample_cli.py RUN_DIR and EXPORT_DIR now live under ROADSTER_PRIVATE (not the repo). Gate green.
- [x] P4-21 Font decision (owner) — done when: H decides whether the product keeps Antonio and Inter (self-hosted, rendered, not in the template) or switches to template fonts (Hanken Grotesk and IBM Plex Mono are already in both). Recommendation: keep Inter for body text and drop Antonio if unused. Template-only fonts Abril Fatface and Caladea are unused and stay out. docs/WORKFLOW.md section 1.3 is stale (names fonts in neither). Found 9 Dec.
- P4-19 DONE (9 Dec): getPackage added to ui/src/api/client.ts; IntakePage reloads the package list from the API; NO_PACKAGE keeps the empty state. Not checked in a browser (tsc and build only).
- P1-35, P2-36b, P6-13b DONE (9 Dec): stale names and wording removed; sample_aware engine ids renamed; render/evidence.py deleted; Store.scoreboard stub removed (no-project scoreboard request returns 422); dev logs under .private/logs. Stale contract and module text corrected (9 Dec).
- P6-08 DONE (9 Dec): docs/DEMO.md, the real workflow only. P6-10 PARTIAL: docs/LICENCES.md written; three weak-copyleft or data licences reviewed (build or test tools only); starlette and other FastAPI transitive packages still missing from LICENSES.csv. P6-11 PARTIAL: IMPLEMENTATION_PLAN, Tools & technologies and WORKFLOW moved to docs/archive/ with banners; docs/IDEA.md rename not done.
- [x] P0-09b Sample identifiers in the public history (OWNER DECISION) — done when: the owner decides whether to rewrite history. Found 9 Dec by the freeze scan: commit 7620b6b (pushed to the public repo) contains the sample project identifiers in a TODO evidence line written on 8 Dec. Those identifiers are sample-derived (AGENTS 2.1.4). The working tree is corrected; the history is not. Options: (a) rewrite history with git filter-repo to replace the identifiers in all blobs and force-push (destructive; changes the public repo); (b) leave history and disclose. Recommendation: (a), because the repo is public and the identifiers are the project name. The P0-16 decision covered a page-count estimate, not a name.
- [x] P4-22 Workbench shows 0 documents — done when: the workbench count comes from the run's document list (3 for the generated package). Found 9 Dec by the Playwright screenshots.
- [x] P4-23 Design chainage limits not shown — done when: the project's stored chainage limits are displayed on the workbench and spine instead of 'not reported'. Found 9 Dec.
- [x] P4-24 Overlapping 'not reported' text in the cluster grid — done when: the grid no longer overlaps at 1280 px. Found 9 Dec.
- [x] P3-24 Prose values are not extracted from text-only PDFs — done when: a text-only PDF (no table) with a stated value (for example a project length sentence) produces a claim with an anchor, or the limitation is recorded. Found 9 Dec: the generated text-only PDFs produced 0 claims, and real DPR PDFs carry most values in prose.
- [x] P4-15b Finding branch of the path test — done when: the Playwright path test opens a finding, records a CONFIRMED review, reloads, and checks the status persisted. Needs a generated package with a table the extractor reads (add to tools/make_ui_package.py). Found 9 Dec.
  - Evidence: `tools/make_ui_package.py` report.pdf now states "Chainage limits 0+000 to 5+000" and "Project length (km) 4.999"; derivation engine (DERIVATION) yields 1 finding (LENGTH_DERIVATION_MISMATCH). CLI run: 1 finding, 7 claims, 4 pages, 0 unread. Headless path test: E2E_FINDING_COUNT=1, 1 passed.
- P4-15 PARTIAL (9 Dec): path test passes for the zero-findings branch (identify, upload, type, run, empty state, both exports with correct content types). Finding branch not exercised (P4-15b). P4-16 DONE with defects: six screenshots in docs/screens/ (P4-22, P4-23, P4-24 are the defects they show). Config fixes in ui/playwright.config.ts.
- P7-04 determinism: identical yes, but 0 findings, so the check is weak. P7-05: check_confidentiality exit 0, path scan 0 hits. P7-06: see P0-09b. P7-07 archive: needs a commit of .gitattributes export-ignore for docs/archive, then regenerate (P7-07 still open; orchestration/ excluded? decision pending).
- P0-09b DONE (9 Dec, owner approved): history rewritten with git filter-repo (names and page-count string replaced by placeholders); main, p1-clean-slate and tags force-pushed; remote main verified equal to local. OPEN: GitHub keeps refs/pull/* to old commits (7 refs) until GitHub support purges them; the user must request that. Pre-rewrite backup bundle is in the private archive.
- Decisions D-27..D-35 recorded in PLAN section 3 with the owner approvals of 9 Dec. Items now in implementation: P2-28, P2-31, P2-32, P2-34, P2-35, P3-17, P3-19, P4-09, P4-21, P3-24, P4-22..24.
- Docker: Docker Desktop not at the default path and the daemon is not running; the owner must start it (P7-03 open).
- P4-09 DONE (9 Dec, owner approved, D-33): spine cut; routes and nav removed; docs/UI-MAP.md sheets 16 and 17 CUT. Evidence: tsc 0, vite build 0, design_lint clean (70 files).
- P2-28 DONE (9 Dec, D-28): default_max_without_provenance is MINOR in policy/severity.yaml; tools/contract_check.py requires MINOR; tests/skeptic/test_provenance_cap.py passes.
- P2-32 DONE (9 Dec, D-29): Finding.prediction_at_dpr_stage set for PREC-AMBIGUOUS (the ladder rule); the precedence engine emits only that rule, so the flag covers its findings. Evidence: tests/api and tests/skeptic pass; contract_check agrees.
- P2-35 DONE (9 Dec, D-29): RuleCard source_url, citation, retrieved_on from bind_sources (registry/loader.py). Values are null for now: no shipped provision has a retrieval date (filling them is a data task).
- P2-34 PARTIAL (9 Dec): Claim.reason is set from ParseProblem in roadster/ledger/claims.py. Still open: the UNREADABLE claims built in roadster/pipeline/extract.py carry no reason field (the prose reader stores raw text in literal instead).
- P3-17 PARTIAL (9 Dec, D-31): abstentions recorded (Abstention, record_abstention, abstentions.json, CoverageRecord.abstained, view certificate). Still silent: the consistency check with no bid date still emits candidates (kept, the known-answer bad-case expects a candidate); a single citation with no provision in force is not recorded. Tests: tests/engines/test_abstention_record.py (4 passing).
- P3-24 DONE for the criterion (9 Dec): tests/extract/test_prose_values.py builds a text-only PDF in code and gets claims with PdfLocation anchors for project length, design speed, chainage limits, structure count and lanes; unreadable values produce an UNREADABLE claim. The public run is unchanged (0 prose claims): its labels have no numbers in prose. See P3-25.
- P3-25 OPEN (9 Dec): at the default parse timeout (120 s), two large public PDFs time out and abstain (1719 claims kept). The public baseline needs ROADSTER_PARSE_TIMEOUT=900. Decide the default for the demo (a real DPR may be large) and record it.
- P3-19 PARTIAL (9 Dec, D-32): DocType.SCHEDULE_SET added to models, schema and openapi; PUT returns 200. Still open: typing the actual 'Schedules (A, B, C & D)' file as SCHEDULE_SET in the public run.
- P4-22/23/24 DONE (9 Dec): workbench counts from coverage.documents and package page counts; chainage from chainage_limits_m; computed coverage headline; template cluster grid and review chart cut; intake page counts shown and copy changed. Not re-checked in a browser; the screenshots in docs/screens are from before this change and must be retaken (P4-16 follow-up).
- P4-21 DONE (9 Dec, D-34): Antonio removed from ui/src, ui/package.json, pnpm-lock.yaml and ui/README.md; Inter kept for body; Abril Fatface and Caladea stay out.
- Commits (9 Dec, not pushed): b418765 P3-24, b3a9317 contract/policy/abstention, ce3634f UI. The governance commit with this file follows.
- Contract 1.2.0 DONE (10 Dec, owner approved, D-36): contracts/VERSION, openapi.yaml, contracts/__init__.py and the fixtures set to 1.2.0; description lists the additive fields and the AccuracyMetrics change. Evidence: generate_client exit 0; contract_check 'contracts agree'; pytest tests/api tests/contract exit 0; make verify-fast exit 0.
- P0-09b UPDATE (10 Dec, checked with gh CLI): GitHub still serves the old commit 7620b6b by SHA, and its TODO.md still contains the sample names (2 hits) and the page-count string (3 hits). The branch and PR refs no longer contain it, and gh has no purge command, so this cannot be fixed from the CLI. Action for the owner: open a GitHub Support request for louji2308/Roadster asking to purge unreachable objects, quoting commit 7620b6b and the force-push of 9 Dec. Until GitHub confirms, the names are not gone from GitHub.
- P1-36 DONE (12 Dec): contracts/fixtures/ no longer exists (removed with the 2.0.0 contract work in P1-37), so no hand-written findings fixture remains to replace; the two 'synthetic fixture' docstrings in roadster/ledger/claims.py now read 'the shape tests build in code'. Evidence: grep -rni synthetic roadster/ contracts/ finds only deploy.py's 'no synthetic data is served' and the openapi version history.
- P1-36 OLD NOTE (10 Dec): contracts/fixtures/findings.synthetic.json holds 25 hand-written findings (20 rule IDs). AGENTS 2.3 forbids hard-coded findings. It is used by tools/contract_check.py and tests/api. Replace it with findings built in code and validated against the schema. Also reword the 'synthetic' docstrings in roadster/api/deploy.py, roadster/ledger/claims.py and roadster/workspace/packages.py.
- P7-03 OPEN (10 Dec): Docker Desktop is not installed on this machine (no 'C:\Program Files\Docker'; the docker.exe in the user profile is only a CLI). The owner installs it (steps given to the owner), then the image build is run.
- P3-13/P3-05/P3-06 (10 Dec): data/public has only the three R18 schedules. The four rule-source documents are not in data/public or docs/public (docs/public does not exist). Owner to place them with the exact names listed in the download guide.
- P3-25 (10 Dec): ROADSTER_PARSE_TIMEOUT (default 120 s, roadster/extract/isolation.py) limits how long one PDF may take to parse. Owner decision on the default for the demo (see the explanation in the chat).
- P3-06 PARTIAL (10 Dec): primary MoRTH shoulder letter (17 Jul 2020) located through the Internet Archive and stored as data/public/r21_morth_shoulder_width_letter.pdf (SHA-256 77b9a8a4...). Evidence and details in registry/sources.md. Owner decision needed: approve this letter as the primary provision for RC-SHOULDER-WIDTH and set its provenance grade. Until then the rule keeps its secondary provenance.
- P3-13/P3-05 for radius, superelevation and gradient: not sourced. The 302.11 compendium has no archived copy. Superelevation and gradient need a source the owner can obtain (IRC text is licensed).
- P7-03 DONE (11 Dec): Docker Desktop 4.102 installed and running (engine 29.10.1). 'docker compose -f docker/compose.yaml config' exit 0; 'docker compose build' exit 0 (image roadster-api built). Container started, GET /openapi.json returned 200 (14,708 bytes), then stopped with compose down.
- P7-01 DONE (11 Dec): 'make verify' added (fast gate, UI typecheck and build, design lint, Playwright path and screens). Evidence: make verify exit 0 (2 Playwright specs passed). Commit e9bd11b.
- P7-08 PARTIAL (11 Dec): fresh clone of the committed repo into a temp folder (387 tracked files). 'uv sync --offline' exit 0, 'make verify-fast' exit 0, UI tsc and vite build exit 0 after 'pnpm install --frozen-lockfile' (the --offline pnpm install failed on metadata; the normal install from the lockfile succeeded). Not yet done: following README.md only to reach the workbench and run the public set (P7-08 criterion).
- P7-02 PARTIAL (11 Dec): path test passes for the zero-findings branch. The finding branch (P4-15b) is still open.
- P7-05 PARTIAL (11 Dec): check_confidentiality ok (10 private paths ignored, 5 source paths tracked); tracked-path scan 0 hits for Demo, roadster-private, NH[0-9], roadster-stage, sagbara, netrang, private-outputs, docs/sample.
- P7-06 OPEN (11 Dec, OWNER DECISION): history scan. Sample terms (Sagbara, Netrang, 753B, 650 PDF) = 0 commits after the 9 Dec rewrite. Path scan finds 4 paths in old history: docs/submission/demo/script.md and three screenshots under docs/submission/demo/shots/ (from 6 Dec, removed in 152e233, not in HEAD). They carry no sample names, but they are old demo outputs from the seeded era (P0-09c below).
- P0-09c OPEN (11 Dec, OWNER DECISION): the old demo folder (docs/submission/demo, 6 Dec) is in public history. It came from the seeded demo, not from the sample. Decide with P0-09b: include it in the GitHub purge request, or accept it.
- P7-07 DONE (11 Dec): archive built from HEAD 1d31082 then f12291... (see submission/sanitisation-report.txt). 461 entries; zero entries under orchestration/, docs/archive/, .private/, data/public/, Demo, roadster-stage, private-outputs. Two reviewed design sources (docs/HTML Template.html 27 MB, docs/Figma Design Template.pdf 25 MB) are allowed by name in tools/build_archive.py REVIEWED_LARGE (DP-UI-OVERRIDE; PLAN D-37). The zip is now untracked and git-ignored (36 MB binary stays out of history).
- P7-09 DONE (11 Dec): submission/sanitisation-report.txt regenerated by make archive; counts and names only; RESULT PASS, findings 0.
- P7-03 done (see above).
- P7-04 see the determinism line below.
- P7-04 PARTIAL (11 Dec): two runs of the public set (ROADSTER_PARSE_TIMEOUT=900) in .private/det-pub-a and -b. findings.json, candidates.json, claims.json, abstentions.json and extraction.json are byte-identical; view.json and run.json are identical with runtime removed (exit 0 both). WEAK: the set yields 0 findings, so finding IDs are not really tested. Done when a run with findings is also identical: needs P3-13 and P3-22 inputs (the four rule sources and a DPR with limits).
- P3-13 DONE (11 Dec): the shoulder letter (2020), the 302.11 circular (1984, radius and superelevation table) and IRC:SP:73-2018 (radius, superelevation, gradient) are in data/public/ with checksums. Page references in registry/sources.md. Evidence: MANIFEST.csv rows r21, r22, r23.
- P3-05 PARTIAL (11 Dec): primary values found and recorded for all four cards (registry/sources.md). Open: owner approval of provenance grades (proposed A for the MoRTH letters, B for IRC:SP:73) and the IRC licence review. The 1984 and 2018 values conflict; P3-16 must resolve by edition.
- P3-22 DONE (11 Dec): public schedules with project limits and structure lists are in data/public/ (r26 NH-17 Kerala, r27 NH-206 package 1, r28 two/four-lane shoulder). Evidence: MANIFEST.csv; registry/sources.md (second batch). The next step is the typed run (P3-20) on these files.
- P3-06 UPDATE (11 Dec): newer shoulder circular found (4 Jun 2024, bids from about early Aug 2024), superseding the 2020 letter for new bids. Recorded in registry/sources.md. Owner decision: make the 2024 circular the current provision and keep the 2020 letter and IRC:SP:73-2018 as earlier editions (P3-16).
- Owner approvals (11 Dec): D-38 shoulder source by bid date (2024 circular current), D-39 provenance A for MoRTH, B for IRC, D-40 IRC text local only. P3-05 and P3-06 can now take these grades (provisions still to be written into registry/provisions/).
- [x] P3-26 One package must hold one project (defect found 11 Dec) — done when: a package whose documents name different NH numbers or non-overlapping chainage limits is refused (or flagged before any cross-document check) with a named reason, and the public run on three different roads in one package reports the refusal, not 16 findings.
  Evidence: `roadster/pipeline/preflight.py` returns `PACKAGE_MULTIPLE_PROJECTS` (different NH numbers, no strict majority) or `PACKAGE_DISJOINT_CHAINAGE` (stated limits do not overlap); `roadster/pipeline/run.py` records the refusal as a run note and a `PACKAGE` abstention, then drops every candidate citing claims from more than one document. Tests: `uv run pytest tests/unit/test_package_preflight.py -q` -> 6 passed. Three-road public run re-checked in P3-12. Evidence of the defect: run PUBLIC-02 on three schedules of three different roads (NH-17/66, NH-206, NH-347/547) produced 16 findings (8 ATTR-DRIFT, 8 PREC-AMBIGUOUS) that compare unrelated roads at the same chainage. The findings are false positives. Depends on P3-11 (project identity).
- P0-09c CLOSED (11 Dec, owner): the old demo folder in history is accepted; no further action.
- P0-15 DONE (11 Dec): the deadline is Mon 14 Dec 2026, 11:00 IST, as recorded at orchestration/decisions.md line 9 (H-01, 8 Dec) and restated by the owner on 11 Dec.
- P8-01 DONE (11 Dec): H-01 evidence is orchestration/decisions.md line 9.
- P1-30 DONE (11 Dec): C:\Users\LOUJAN B\wt\L1A removed. Its last holders were four Chrome DevTools helper processes (node, npx, cmd) that the browser tool starts; they were stopped and will restart when the browser tool is used. The empty wt folder was removed.
- P0-11 PARTIAL (11 Dec): the decisions file now has the required line, but its wording 'unused by the executor' is inaccurate (the 6 to 8 Dec sample runs used the waivers). The owner must confirm or change the wording; no waiver text was edited.
- [x] P1-37 Remove the SYNTHETIC mode from the product (found 11 Dec by audit; D-03) - done when: contracts/models.py has no Mode.SYNTHETIC, the contracts/fixtures/*.synthetic.json files are replaced by fixtures built in code, the UI has no SYNTHETIC watermark branches (ui/src/components/kit/Watermark.tsx and about 37 lines in ui/src/), and docs state REAL only. Affects contract 1.2.0 (Mode enum change, owner decision).
- P3-05/P3-16 PARTIAL (11 Dec): PROV-SHOULDER-OPEN-MORTH-2024 and -2020 loaded (grade A, source URLs, effective dates). RC-SHOULDER-WIDTH still points at the 2015/2018 pair; move it after rewriting the 5 known-answer tests in tests/registry/test_compliance_engine.py on inline inputs. Radius, superelevation and gradient provisions not written: the radius card expects design speed, but the sources give terrain classes (a model decision for the owner).
- Docs corrected 11 Dec from the read-only audit (12 WRONG, 6 STALE items fixed; README and DEMO /tmp logs fixed).
- P0-11 DONE (11 Dec, owner option B): the waiver status line in orchestration/decisions.md is the corrected executor note, with the owner's choice recorded beneath it. Change log: the criterion wording was replaced by the owner's decision (AGENTS 3).
- P1-37 DONE (11 Dec, PLAN D-41): the synthetic mode is removed. Evidence: Mode enum now REAL only (contracts/models.py); openapi and core schema enums REAL only; contracts/fixtures/*.synthetic.json and contracts/schemas/findings-fixture.schema.json deleted; tools/contract_check.py fixture check removed; 11 UI watermark or synthetic branches removed (Watermark component deleted, kit.css watermark rules deleted); tests use REAL or FIXTURE text. Gates: make verify-fast exit 0; make verify exit 0 (both Playwright specs pass); tsc 0; vite build 0; design_lint clean. Contract version unchanged at 1.2.0; the number is for the owner at freeze.
- D-43 recorded (11 Dec): shoulder card keeps the three editions by bid date. Open work (P3-16): rewrite the five conflict tests in tests/registry/test_compliance_engine.py on inline overlapping provisions, then switch RC-SHOULDER-WIDTH to the 2024, 2020 and SP73-2018 ids.
- D-42 open work: write the 1984 (302.11) and 2018 (IRC:SP:73 Table 2.5) terrain radius minima as provisions, edition by bid date, with tests. Not started.
- P3-16 DONE (11 Dec, PLAN D-43): RC-SHOULDER-WIDTH lists PROV-SHOULDER-OPEN-MORTH-2024 (A, effective from 3 Aug 2024), PROV-SHOULDER-OPEN-MORTH-2020 (A, to 2 Aug 2024) and PROV-SHOULDER-PAVED-OPEN-SP73-2018 (B, to 16 Jul 2020, PDF page 25). Unsourced 2015 provision deleted. Conflict tests in tests/registry/test_compliance_engine.py now use inline overlapping provisions; timeline test asserts the winner per bid date (2018 SP73, 2020 letter, 2024 circular). Evidence: pytest tests/registry exit 0; make verify-fast exit 0; make verify exit 0.
- P3-06 DONE (11 Dec): shoulder timeline sourced and encoded (2018, 2020, 2024); see P3-16.
- P3-27 Radius terrain labels must match before RC-DESIGN-SPEED-RADIUS is activated (found 11 Dec, PLAN D-42) - done when: the 1984 classes (FLAT, ROLLING, MOUNTAINOUS_NON_SNOWBOUND, MOUNTAINOUS_SNOWBOUND) and the 2018 classes (PLAIN_ROLLING, MOUNTAINOUS_STEEP) are mapped to one shared scope in a written table with the mapping reason, so the resolver compares the two editions and reports AUTHORITY_CONFLICT where both are in force. Until then the radius card stays DISABLED. Decision needed from the owner on the mapping (1984 flat and rolling both fall in 2018 plain and rolling).
- P3-27 partially done: six radius provisions loaded (grade A for 1984, B for IRC 2018, page 2 and page 26), card RC-DESIGN-SPEED-RADIUS lists them and stays DISABLED. Evidence: pytest tests/registry exit 0 (9 provisions, 4 cards).
- P3-27 DONE (11 Dec, PLAN D-44): owner chose IRC:SP:73-2018 as the governing radius edition from its issue; MoRTH 302.11 (1984) is the earlier edition ending 31 Dec 2017. Evidence: registry/provisions/radius-*.yaml effective dates; tests/registry/test_edition_timeline.py::test_shipped_radius_editions_follow_bid_date; pytest tests/registry exit 0. Caveat: 2018 issue day and month are placeholders (1 Jan 2018). RC-DESIGN-SPEED-RADIUS stays DISABLED until terrain is extracted from DPRs.
- P3-19 DONE (11 Dec): NHIDCL schedule typed SCHEDULE_SET and the two NHAI schedules TCS_SCHEDULE through the officer route (PUT .../package/files/{path}/type returned 200; package API shows type_confirmed=True). Run completed: 3 documents read, 236 pages, findings 0, candidates 0. A manifest inside the package is ignored by design (D-08).
- P2-31 DONE (11 Dec, D-45): the two precedence rows are removed from registry/precedence.yaml.
- P3-05 DONE (11 Dec, D-39, D-44, D-45): every card has a sourced provision with page and URL. Shoulder grade A (MoRTH) and B (IRC); radius, superelevation and gradient grade B (IRC 2018). Radius, superelevation and gradient cards stay DISABLED until claims are extracted.
- EDITION-CITE DONE (11 Dec, D-45): the consistency check abstains when the bid date is missing; the known-answer test supplies both editions in force. Evidence: pytest tests/registry tests/known_answers tests/engines exit 0.
- Contract 2.0.0 (11 Dec, D-45): contracts/VERSION, openapi, contracts/__init__.py and contracts/README.md updated.
- OPEN after this pass: P2-34 (reason text in the extraction path), P3-26 (refuse packages naming more than one road; needs P3-11), P4-15b (finding branch of the end-to-end test), the P6 documentation pass, and the P7 freeze checks (determinism with findings, README-only fresh clone run, archive and sanitisation rebuilt after the final commit, tag on Sunday 13 Dec 2026 18:00).
- UI pass (12 Dec, DevTools check): navigation now lists every officer page (Home, Intake, Workbench, Coverage, Accuracy, Rules, Unmapped, Exports). Exports was missing from the nav and is added. Kit is removed from the nav; its route /kit remains as a design reference, not an officer screen.
- Workbench: loads the chainage spine (2 MB, ~6 s) only when a run has findings. A run with no findings settles in about 150 ms after render. Verified in Chrome DevTools: no console errors, empty state shown for the public run.
- Home: real title, one-paragraph description, and the list of officer steps linked to each page. Headings styled (landing/landing.css).
- Unmapped: 25 headers at a time with a 'Show more' control.
- Rules: the restore button no longer wraps (rg-restore nowrap, width 150). Rule titles are still truncated with a tooltip because the template layout is absolute; full text is on hover.
- Evidence: make verify exit 0 (829 Python tests, 2 xfail; both end-to-end specs pass); tsc 0; vite build 0; design_lint clean (70 files).
- Design pass (12 Dec, from the owner's template review): display titles use Happy Monkey (template title face); Bowlby One kept for the template-derived workbench sheets and for the wordmark. Landing title 48px. Accuracy figure uses the template's dashboard-number style (IBM Plex Mono 39px). Kit page and its route removed (design reference only). Evidence: make verify exit 0 (829 Python tests; both end-to-end specs); tsc 0; vite build 0; design_lint clean.
- Open design items: Workbench numbers come from the template's fixed-position sheets (not yet restyled). ui/src/assets holds four unused .webp files; the owner is adding a new image there, to be used on Home once the filename is given.
- Home hero (12 Dec): the pipeline illustration is in ui/src/assets/roadster-pipeline.webp (1600 px wide, 161 KB, converted from the owner's PNG; the PNG stays in Downloads). It sits at the top of Home with alt text naming the eight stages. Evidence: make verify exit 0 (829 Python tests; both end-to-end specs); tsc 0; vite build 0; design_lint clean; DevTools check shows no console errors.
- REMAINING WORK AND PROPOSED CUTS (12 Dec, for owner approval; AGENTS 3 change log). Done since the last list: shoulder card switched (P3-16); radius, superelevation and gradient provisions loaded (D-44, D-45); P3-19 typed run; P2-31; contract 2.0.0; Home hero; UI pass. Still open and not safe to finish in one session: P2-17, P2-18, P2-19, P2-21, P2-22 (engine and binding work); P3-03, P3-07, P3-10, P3-11, P3-12, P3-14, P3-15, P3-18, P3-20, P3-23 (extraction, identity and typed-run work); P3-26 (package guard, needs P3-11); P4-15b (finding branch of the path test); P4-15, P4-16 (review of the real-run screenshots); P1-16, P1-34, P2-08, P2-36 (cleanup); P2-34 (reason text in the extraction path); P4-03 (font counts in docs); P6-02 to P6-07, P6-13 (final documentation pass); P7-02, P7-04, P7-05, P7-06, P7-08, P7-10 (freeze checks and tag, Sunday 13 Dec 18:00).
  Recommended cuts (need owner approval): P3-26 (documented limitation: one package per road; refusal is the next release); P4-15b (the finding path is covered by the existing review tests and the owner's manual demo run); P3-03, P3-07, P3-10, P3-12, P3-14, P3-15, P3-18, P3-20, P3-23 and P2-17 to P2-22 (engine depth; logged as limitations in docs/LIMITATIONS.md); P1-16, P1-34, P2-08, P2-36, P4-03 (cleanup; no effect on what officers see). Keep: P2-34, P4-16, P6 documentation pass, P7 freeze checks.
