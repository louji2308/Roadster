# Roadster final product and implementation handoff

> **Start here in the new session.** Read [AGENTS.md](../AGENTS.md), [PLAN.md](../PLAN.md), and [TODO.md](../TODO.md), then run `git status --short --branch` and `git log -5 --oneline`. This file describes the approved product direction and the work left to build. Use the newest checked-out code and preserve edits already in the worktree.

> **First task.** Verify the current pipeline and UI against a fresh local test run, then fix the misleading project-length evidence. Build the tree on top of the existing Workbench only after that regression passes.

**Prompt for the new session**

```text
Read AGENTS.md, PLAN.md, TODO.md, and docs/DEMO.md. Implement the
findings Workbench from the handoff in docs/DEMO.md. Start at Task 0,
preserve existing work, and verify each task before moving on.
```

## The product in one minute

An officer uploads a highway DPR package, checks how the files are classified, and clicks **Start reading**. Roadster reads the files locally, saves the values with their page or cell locations, and runs its checks. It records findings that need review and explains which checks it could not finish. The officer explores the findings in a tree, opens the evidence, records a decision, and exports the review.

```text
Upload DPR package
  → Confirm document types
  → Start reading
  → Read files and record unread material
  → Save values with their source pages or cells
  → Match related records and run checks
  → Challenge possible false alarms and save the run
  → Explore every finding and coverage gap
  → Record officer decisions
  → Export the workbook and draft letter
```

The findings tree is the improvement to the review experience. It uses the observations and coverage records the existing pipeline produces.

## What we have and what we improve

| What works today | How we use it in the final product |
| --- | --- |
| **Intake and processing.** Upload, file-type confirmation, and run progress work today. | Keep the same screens and job flow. Give the completed run a clear **Explore findings** entry point. |
| **Reading, matching, checks, and refutation.** The local pipeline already reads supported inputs, matches source records, runs comparisons, and records findings and abstentions. | Keep the pipeline and saved runs. Build the tree from those real results and correct any evidence that misrepresents a calculation. |
| **Workbench and finding detail.** The register supports search and filters. The detail screen already presents evidence and saves officer reviews. | Keep the register as a list view. Open the tree as the main view and reuse the detail and review components as the panel beside it. Preserve direct links to individual findings. |
| **Coverage, document inventory, rule details, and structure matrix.** These views already explain checks and specific cross-document relationships. | Link to them from the tree and run summary. Use the structure matrix where it helps explain a structure comparison. |
| **PDF and XLSX downloads.** The downloads use stored findings and review status. | Keep the full workbook and the existing PDF download. Match their finding IDs and evidence to the tree. A shorter selected PDF can be added after the complete record is reliable. |

The current browser rehearsal passed upload, review persistence, and both downloads on a generated test package. That package exercised one chainage-length conflict. The findings tree and a rehearsal across the real package's populated branches are still planned. The live API on port 8000 reported contract 2.2.0 during the latest check. The current checkout uses 2.3.0 for the detailed run overview.

## What the final screen looks like

```text
Project     Completed run     Pages read / total     Findings     Open reviews
Search           Category     Verdict     Severity     Document     Review status

FINDINGS TREE                              SELECTED FINDING
├─ Document disagreements                  Issue and location
│  ├─ Dimensions and widths                Severity · verdict · review status
│  │  └─ Open an actual finding
│  └─ Governing source or revision          Source A              Source B
├─ Chainage and schedules                  Page / cell           Page / cell
├─ Structures and counts                   Marked evidence       Marked evidence
├─ Quantities, costs, and workbooks
├─ Other findings in this run              Values or calculation
└─ Coverage                               Why Roadster raised it
   ├─ Unresolved checks                   Suggested action and review controls
   └─ Unread or unassessed material

List view     Document details     Coverage     Structure matrix     Rules     Exports
```

- **Left side.** Open an issue area, open a rule, and pick a finding. Branch counts come from the run. Every finding has one place in the tree. Search and filters help locate an item. Rules without a category appear under Other findings. The same item can be opened by its existing direct link.
- **Right side.** Show what disagrees, where it came from, which source applies or why that is unclear, and the suggested action. The reviewer can confirm, flag for follow-up, mark not useful, or resolve the issue using the existing controls. Keep the tree, search, and selection in place while they inspect the source and return.
- **Coverage.** Show unread pages and unresolved checks with their reasons. Keep the coverage totals distinct from the findings total. An inconclusive finding keeps its verdict and remains reachable in its finding branch.

For example, a road-length finding should show the stated length beside the length calculated from the start and end chainages, with references to both source statements. The current test run detects this issue, but its detail can show the start chainage as the second value. Correct the detail and export together so the reviewer sees the same comparison everywhere.

## Build order

| Order | Work | How we know it is ready |
| --- | --- | --- |
| 1 | Run the current build with the matching local API. Verify Intake, processing, stored results, reviews, and exports on one test run. | The overview opens on the intended API and all screens point to the same run. |
| 2 | Fix the evidence presentation before placing it in the tree. Start with derived length and check other multi-input findings. | Every shown comparison uses the right values or calculation. The detail, workbook, and PDF point to the same evidence. |
| 3 | Add the tree beside the existing detail panel. Group by issue area, then rule, then finding. | Every finding ID in the run appears once in the tree. Selecting any item opens its evidence. Search, filters, the list view, and direct links still work. An item stays selected after a review is saved. |
| 4 | Connect Coverage and exports to the same run and verify the counts. | Tree totals and workbook findings reconcile by ID. Coverage identifies unread pages and unresolved checks with their reasons. The first screen shows the tree and evidence panel at presentation size. |
| 5 | Rehearse with a permitted real DPR package. The owner checks the sources and decisions for the findings in the judging run. | Every populated branch is ready to present, and the judges can choose any individual finding and trace it to evidence and the export. |


## Implementation handoff for the next session

### Baseline and decisions

- The pipeline and review UI are already implemented. P10-16 added the latest reference, KMZ alignment, station-equation, width, and clearance evidence support in commit `29bfcff`. P12-08 handles older Workbench APIs and stored serial-number comparisons in `e74af78`. These are reference commits. Check for later work before repeating a change.
- The last browser rehearsal passed upload, saved review, and both downloads on a generated package. It produced one Minor `DERIVATION` conflict. That verifies the workflow. Multi-category browser coverage and the owner-verified demo run still need evidence.
- The tree is a new **view of the existing findings**. Keep `Finding.id`, review actions, source anchors, saved workspace runs, rule policy, and output download routes. Use existing APIs for the first implementation. If a verified requirement needs a contract change, document the gap and follow the repository's contract procedure.
- The single active item and commit rules in [TODO.md](../TODO.md) and [AGENTS.md](../AGENTS.md) govern execution. This handoff sets priorities for the requested work. Register scoped tracker items before editing product code.
- The owner handles any restricted DPR and decides where it may be shown. Use generated fixtures for automated tests and counts-only verification. Keep real sample files and derived material outside the repository.
- Keep the current design tokens and components. Keep **MACHINE-GENERATED — FOR OFFICER REVIEW** on findings screens and exports. Leave disabled standards cards and missing engineering thresholds for the owner to resolve.

### Code map

| Responsibility | Starting files and functions |
| --- | --- |
| Upload, file confirmation, and processing state | `ui/src/pages/intake/IntakePage.tsx`, `ui/src/pages/intake/IntakeRunScreens.tsx`, `ui/src/App.tsx` |
| Run stages and stored evidence | `roadster/workspace/run.py::run_workspace`, `roadster/pipeline/run.py::run_pipeline`, `roadster/workspace/view.py::build_view` and `load_view` |
| Workbench data and filters | `ui/src/pages/workbench/findingData.ts::loadWorkbench`, `ui/src/pages/workbench/FindingsWorkbenchPage.tsx`, `ui/src/api/client.ts`, `roadster/api/store.py::list_findings` |
| Run counts and coverage | `ui/src/pages/workbench/RunOverview.tsx`, `roadster/workspace/overview.py::build_overview`, `ui/src/pages/coverage/CoveragePage.tsx`, `ui/src/pages/coverage/AbstentionsPanel.tsx` |
| Evidence and persisted review | `ui/src/pages/workbench/FindingDetailPage.tsx`, `FindingFacts.tsx` in the same folder, `ui/src/components/evidence/EvidenceCrop.tsx`, `findingData.ts::loadFindingScreen` and `saveReview` |
| Calculation evidence | `roadster/engines/derivation/engine.py`, `roadster/engines/derivation/claims.py`, `roadster/engines/arithmetic/__init__.py::_derived_length`, `roadster/skeptic/engine.py::challenge`, `roadster/skeptic/refutations.py::check_rounding` |
| Whole-run record and downloads | `roadster/api/app.py::export_project`, `roadster/export/model.py::build_context`, `roadster/export/pdf.py`, `roadster/export/xlsx.py`, `ui/src/pages/exports/ExportsPage.tsx` |

Start with `loadWorkbench(filter)`. It returns `all` for the full reviewable set, `items` for the current filtered set, `statusById` for officer status, and `claimsById` for cited source locations. It already filters old cross-document serial-number comparisons. Use the unfiltered result to reconcile the run and the filtered result to draw the current view. Get run identity from `getOverview(projectId)`. For evidence, use each `FindingValue.claim_id` to locate its claim and anchor. The PDF crop and workbook cell routes already use that ID.

### Task 0 · Reproduce the baseline in isolation

- Check `contracts/VERSION` and the API's `/api/meta`. At the last check, the checkout expected 2.3.0 and the parallel server at port 8000 returned 2.2.0. Start a separate test instance with a local temporary data directory and available ports. The Playwright config already does this. The failure to watch for is a missing overview route or a browser pointed at a different API.
- Run `pnpm --dir ui run test:e2e path.spec.ts` from the repo root. Expect the upload-to-export scenario to pass. It creates its own generated ZIP. The existing branch that allows zero findings is a smoke-test fallback. The new tree acceptance test must assert that findings exist and exercise multiple categories.
- If the default Playwright ports are occupied, set `$env:ROADSTER_E2E_API_PORT = '18781'` and `$env:ROADSTER_E2E_UI_PORT = '5191'` in the test terminal after checking those ports are available. The test config creates its own temporary data directory when `ROADSTER_E2E_DATA_DIR` is unset.
- Capture the checkout revision, contract version, and generated run counts for the tracker. Open a derived-length finding before changing code and verify that its second displayed value can be the start chainage.

### Task 1 · Correct the evidence before changing layout

- Add a case to `tests/skeptic/test_engine.py` for `LENGTH_DERIVATION_MISMATCH`. The generated inputs are a stated `4.999 km` and endpoints `0 m` and `5,000 m`. Expect a `5.000 km` computed span, both endpoint claim IDs preserved, and a comparison that clearly names the stated and computed lengths. A second case should keep the two-decimal arithmetic path's existing behavior when `4.999` and `5.000` round to the same value.
- Add a BOQ line-amount case in the same file for the `AMOUNT != QUANTITY x RATE (2 DP, ROUND_HALF_UP)` candidate from `roadster/engines/arithmetic/__init__.py::_line_amounts`. Use quantity `2`, rate `5`, and stated amount `12`. The observation should compare the stated amount with `10.00` and cite the amount, quantity, and rate. The generic first-different-pair renderer can otherwise present the quantity as the competing amount.
- In `challenge`, branch on the specific length reason before the generic first-different-pair display path. Use the candidate's actual source operands. The three-decimal derivation uses the two endpoint claims; the two-decimal arithmetic path uses the declared span claim. Preserve each path's precision and round-half-up behavior:

```python
computed_km = ((end_m - start_m) / Decimal("1000")).quantize(
    kilometre_quantum, rounding=ROUND_HALF_UP
)
```

- Keep the original source claims in `Finding.values` and use real source anchors. Put the computed comparison and operand labels into the backend's locked wording payload and the appropriate rounding context. Keep the derived calculation visible in the finding text. If an operand is unavailable or cannot be parsed, use the existing incomplete or inconclusive path. Keep numerical computation in Python. Add a test that a located operand remains reachable by its claim ID after storage.
- For the BOQ line, identify the three claims by `boq_amount`, `boq_quantity`, and `boq_rate`, and use the existing two-decimal round-half-up calculation for quantity × rate. Use the calculated and stated amounts as the comparison in the explanation, with quantity and rate shown as supporting inputs. Preserve the rule's existing rounding and units. Run the numeric rounding check on the stated and calculated amounts in the same unit.
- Check `FindingDetailPage.tsx` and its evidence components for a two-column assumption. For a calculated result, label the source operands explicitly and show the computed comparison above the source cards. Use the recorded box or cell when present; otherwise show the available reference and the evidence refusal reason. Verify that every supporting operand can be inspected even when the primary evidence pair has only two anchors.
- Update the shared export formatting in `roadster/export/model.py` where needed so the PDF and XLSX give the same comparison and source references. When a supporting operand needs its own locator, look it up from the cited claims in the same workspace view. Keep the original finding ID and the review status. Exercise both export formats in their existing tests.
- Run `uv run pytest -q tests/skeptic/test_engine.py tests/export/test_letter.py tests/export/test_workbook.py`. Expected after the fix: the derived case shows the computed length in kilometres, both endpoint citations survive, both export tests agree, and existing finding tests still pass.

### Task 2 · Add a tree to the existing Workbench

- Create `ui/src/pages/workbench/findingTree.ts` as the pure grouping and sorting module, and `FindingsTree.tsx` plus `findingsTree.css` beside it for the view. Modify `FindingsWorkbenchPage.tsx` to render the tree first and keep the current register available as **List view**. The tree consumes `loadWorkbench` results and leaves the rules, pipeline, and severity policy in their existing modules.
- Map known families to these display groups. Unknown families go under **Other findings**. Use the canonical finding family for one primary branch. A paired precedence result may also show a badge or link on the same item.

| Group | Existing families |
| --- | --- |
| Document disagreements | ATTR-DRIFT, UNIT-MISMATCH, IDENTITY, PREC-AMBIGUOUS, REVISION-CHANGE |
| Chainage, schedules, and alignment | CHAIN-ORDER, CHAIN-LIMIT, BASIS-MIX, INTERVAL-GAP, DERIVATION, KMZ-SPACING, ALIGNMENT-LENGTH |
| Structures and counts | COUNT-MISMATCH, STRUCT-MISSING, SPAN-LIMIT, CLEARANCE-LIMIT |
| Quantities, costs, and workbooks | ARITH-TOTAL, NUM-WORDS, BOQ-DUP, BOQ-UNIT, BOQ-QTY-LENGTH, WORKBOOK-ERROR |
| Standards and references | EDITION-CITE, CODE-LIMIT, XREF-DANGLING when a stored finding carries that family |

- Count branch totals by unique `finding.id`. Full totals use `all`, filtered totals use `items`, and **Open** means status `OPEN`. Keep `FOLLOW_UP` visible separately when showing review counts. Within a branch put open and follow-up work first, then use the existing `SEVERITIES` order, then stable finding ID. Display findings once even when two rule filters match.
- Keep the URL `/workbench?finding=<finding-id>` for a selected leaf and retain `/findings/:id` for existing direct links. Expand the matching branch when opening a selection. An explicit filter that hides it should show that it is outside the current filters and allow the filters to be cleared. When a different run opens, clear any selection that does not belong to it. Reuse the stable finding ID in links and review writes.
- Extract a reusable detail panel from `FindingDetailPage.tsx`. Use the already loaded `claimsById` and status map for the selected item; a direct finding page can continue using `loadFindingScreen`. Reuse officer, reason, remarks, and saved-status handling. After a review write, refresh the relevant status and counts while keeping the tree expanded and the same finding selected.
- At desktop widths, show the tree and selected panel side by side above the longer report sections. At narrower widths, stack them and keep selection accessible. Use native disclosure and button semantics with visible keyboard focus. Preserve loading, empty, no-match, unavailable-evidence, stale-data, and API-error states. Fetch crops only for the selected item, using the claim ID. Keep workbook evidence accessible through the existing cell endpoint.
- Test with `pnpm --dir ui run build`. Extend `ui/tests/e2e/path.spec.ts` to require findings in multiple categories. The existing generated report can supply the chainage-length branch. A generated test-only `dpr/cost.xlsx` with columns Item code, Quantity, Rate, and Amount and a row with `2 × 5` recorded as `12` can supply a separate BOQ arithmetic branch. Keep these inputs in the test generator, classify them through Intake, and run the actual API and engines.
- Run `pnpm --dir ui run test:e2e path.spec.ts`. Expected: the overview loads on the correct API; both branches open; every served finding is reachable exactly once; a direct link opens its correct leaf; the selected item and its status survive a review; the list view still works.

### Task 3 · Reconcile coverage and exports

- Use `getCoverage` and `getAbstentions` for the Coverage branch. Link its groups to the existing Coverage page and preserve document and page identity. A real page numbered 1 in two documents is two units. Treat missing abstention records in older runs as unavailable. Count findings, rule checks, unread pages, and unresolved assessments with their own labels. Keep inconclusive findings in the findings tree when the API returned them as findings.
- Keep `/api/projects/{project_id}/export?kind=workbook` and `?kind=letter` for the complete run. Compare the findings tab's unique IDs to the tree's unfiltered IDs and check at least one saved review against both. Keep the complete workbook available if any summary letter is later scoped to a selection. Carry the machine-generated marking through both formats.
- Run `uv run pytest -q tests/api/test_overview.py tests/api/test_abstentions.py tests/export` and rerun the browser path. Expected: page numbers shared across files stay distinct, raw missing results show clear states, and exports open with the same evidence and IDs as the selected run.
- At completion, run `uv run ruff check .`, `uv run mypy`, `uv run python tools/contract_check.py`, `uv run python tools/check_confidentiality.py`, `uv run pytest -q`, `pnpm --dir ui run build`, and `pnpm --dir ui run test:e2e path.spec.ts`. Record exact outcomes and follow the repository's local commit process. The owner runs the authorized real-package rehearsal separately.

## How to demonstrate it

1. **0:00–1:00 · Upload.** Show the package on Intake, confirm the file types, and click **Start reading**. Explain the processing steps in one sentence. If using a pre-completed run during the presentation, identify it as the completed run of that same package.
2. **1:00–3:00 · Explore all findings.** Open the completed Workbench and expand every populated branch. Show the actual counts and the kinds of issues found across the package, including issues beyond structures where the results support them.
3. **3:00–5:30 · Let the judges choose.** Open any finding they choose. Show the exact source pages or cells, the values or calculation, and why Roadster raised it. Keep the full tree available so they can open the next finding themselves.
4. **5:30–7:00 · Show Coverage and review.** Open a real unresolved check or unread page and explain the reason. Save an officer decision on a supported observation and reopen it to show that the decision persisted.
5. **7:00–8:00 · Export the record.** Open the full workbook and locate the same finding ID. Show how the draft letter points to the evidence and action. Leave the complete tree available for further exploration in the authorized demo setting.

Use the run's actual findings, severities, and coverage. The owner handles restricted material on their own machine. Keep generated inputs for tests. Show any accuracy figure with its reviewed denominator and describe recall as unmeasured until an independently labelled set exists. See the [hackathon notice](Hackathon%20Notice.pdf), [submission checklist](NOTICE-MAP.md), and [local setup instructions](../README.md).
