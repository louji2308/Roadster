# Roadster demo walkthrough (synthetic seed 0)

Length: about 6 minutes. Everything shown is SYNTHETIC. Every number below was produced by the command named beside it, run on commit `faccbea` plus this branch. Re-run the commands before recording; if a number changes, change the script.

> MACHINE-GENERATED — FOR OFFICER REVIEW. Prototype; confers no right or preference in any NHAI procurement.

## 0. Setup (30 s, off camera)

```
uv run roadster synth --check --seed 0
uv run roadster run --seed 0
uv run roadster serve --port 8000        # API
cd ui && pnpm dev                        # workbench on http://localhost:5173
```

## 1. Intake of seed 0 (45 s)

Open **Intake**. Say: this is the synthetic package, not a real project.

Show the check that the package is the frozen fixture:

```
roadster synth --check --seed 0
→ synth check OK · seed 0 · 11 documents · 327 anchors · 23 defects
```

Point out: 11 documents, 327 anchors, 23 seeded defects. The defects are the answer key; the pipeline never sees it.

## 2. Run the pipeline (45 s)

```
roadster run --seed 0
→ 11 documents · 9 read · 2 abstained
→ 619 claims · 105 empty · 74 candidates · 66 findings
→ steps ingest=ran extract=ran ledger=ran engines=ran skeptic=ran
```

Say: two documents abstained. The system says so rather than guessing. 105 claim slots were empty, and the coverage page is where those gaps are named.

## 3. Findings in the workbench (1 min)

Open **Workbench** (`/workbench`). The list shows 66 findings, all labelled SYNTHETIC with the MACHINE-GENERATED band.

```
GET /api/projects/SYN-PROJECT-01/findings
→ 58 items · severity MAJOR 55, ADVISORY 2, MINOR 1 · verdict CONFLICT 56, INCONCLUSIVE 2
```

Say: a CONFLICT means two sources disagree and the code does not decide which governs. INCONCLUSIVE means the system abstained. Note the volume: 37 of the 58 are `CHAIN-NON-MONOTONIC`, a chainage-order check. Officers will want to filter those; the workbench search and filters do that.

## 4. One finding, with evidence and review (2 min)

Open the finding `CONS-CHAINAGE-MISMATCH` (`/findings/f99d66a373461fc8…`, full id in the URL). It is the only item of that rule in the run.

```
GET /api/findings/<id>  (CONS-CHAINAGE-MISMATCH)
→ family consistency · severity MAJOR · verdict CONFLICT · confidence 1.0
→ values 5150.000 m and 5200.000 m · evidence pages 5 (REPORT) and 1 (SCH_B)
→ governing source none · provision none
```

Walk the page top to bottom:

1. **Evidence pair.** Two extracted cells, one from each document, with document, revision and location (page and bounding box). Values are copied from the source, not inferred.
   - REPORT states **5150.000 m** (page 5); SCH_B states **5200.000 m** (page 1). Observation text: "REPORT states 5150.000 m; SCH_B states 5200.000 m. The governing value is not decided here."
2. **Suggested action.** Descriptive, not a verdict: the officer confirms the governing value and corrects the document that disagrees.
3. **Governing source and provision.** Both show "none recorded". Say so: the system does not name a governing source it cannot cite. Here it cannot decide which document governs, and it says that.
4. **Skeptic checks.** Refutation tests run before the finding was shown. BASIS, REVISION, DEFINITION and READ cleared; ROUNDING cleared because the values differ beyond rounding. PROVISION and SUBTOTAL not applicable.
5. **Confidence.** Shown as raw (uncalibrated) confidence: calibration was not shipped because the held-out check did not establish it. Confidence never changes severity.
6. **Officer review.** Confirm finding, Not useful (needs a reason), Save review. Show the review controls; do not claim beyond what the UI displays.

Do not claim this is a real defect. It is a seeded synthetic one, and the scoreboard (step 6) says whether the system found it.

## 5. Coverage certificate (45 s)

Coverage is the answer to "what did you not read?". Use the API, because the coverage page in the UI does not currently render (see the note under Known issues):

```
GET /api/projects/SYN-PROJECT-01/coverage
→ RC-01 eligible 12 · checked 11 · unassessed 1 · reviewed 4 · unreadable pages 12, 13
→ RC-02 eligible 8 · checked 7 · unassessed 1 · reviewed 3
→ RC-03 eligible 6 · checked 6 · unassessed 0 · reviewed 2
```

Say: unreadable pages are named, never hidden. The 2 abstained documents from step 2 appear here.

## 6. Accuracy card with the SYNTHETIC watermark and Wilson intervals (1 min)

Open **Accuracy**. Show the watermark. Then run the scoring, which writes the scoreboard the card is based on:

```
uv run roadster assure --findings <findings.json> --manifest fixtures/synthetic/seed-0/manifest.json --out <dir>
→ assure scoreboard scored · run run-a0c8b0135600
→ assure headline precision 0.8421 (16/19 mapped raised)
→ assure advisory 46 ADVISORY (no defect family, not in precision)
```

The scoreboard (`scoreboard.json`, same run) carries the intervals:

| Measure | Value | Count | Wilson 95% |
|---|---|---|---|
| Precision (mapped raised) | 0.8421 | 16 / 19 | 0.6243 – 0.9448 |
| Recall (seeded defects) | 0.6087 | 14 / 23 | 0.4079 – 0.7784 |
| Hard negatives silent | 0.8571 | 6 / 7 | 0.4869 – 0.9743 |

Also from the same file: 3 false positives, 9 false negatives, and 65 raised in the scored set.

Say the misses out loud. The 9 misses are: D05-01, D08-01, D09-01, D12-01, D16-01, D16-02, D17-01, D17-02, D19-01. Each has no raised finding in its family. Recall is 14 of 23 seeded defects, and the interval is wide because the seed is small.

**Important:** the scoreboard is produced by `roadster assure`, which writes to disk. The **Accuracy** page shows the scored figures only after that run has written the scoreboard; before it, the page shows "Not scored". The `/api/accuracy` endpoint itself returns `accuracy: null` by design. `shots/accuracy.png` was captured before scoring, so it shows the "Not scored" state and is not the current page. Say this, and read the numbers from the assure output, not from the page.

## 7. Rules page and the circuit breaker (45 s)

Open **Rules** (`/rules`).

```
GET /api/rules
→ 4 rules · ACTIVE 3, ADVISORY_ONLY 1 · provenance A 3, B 1
```

Say: a rule that officers mark Not useful 6 times is demoted to ADVISORY automatically (`DEMOTE_AFTER = 6` in `roadster/circuit/breaker.py`). Every change is logged and reversible. Demotion changes the officer-facing tier only; severity still comes from policy.

## 8. Exports (30 s)

From the workbench or the coverage page, export:

```
GET /api/projects/SYN-PROJECT-01/export?kind=letter     → 200
GET /api/projects/SYN-PROJECT-01/export?kind=workbook   → 200
```

Say: exports are labelled MACHINE-GENERATED — FOR OFFICER REVIEW. The letter export is a SYNTHETIC placeholder in this prototype; it approves nothing.

## Close (15 s)

One sentence: this run found the seeded chainage and BOQ conflicts it was built to find, missed 9 of the 23 seeded defects, and reports its misses and its unread pages rather than hiding them.

## Known issues to disclose on camera

- **Coverage page crashes in the UI.** `/coverage` throws `Cannot read properties of undefined (reading 'map')` (`ui/src/pages/coverage/CoveragePage.tsx`). The API route works (step 5). No coverage screenshot is included for this reason.
- **Accuracy page needs a scoring run.** Until `roadster assure` has written the scoreboard, the Accuracy page shows "Not scored" (step 6).
- **Finding counts reconcile.** The run writes 66 findings. Assure scores 65 of them (CONFLICT, raised); the other is INCONCLUSIVE and is not scored.
- **Observation text repeats a unit.** Some attribute-drift observations read "4 x 20 m m" (`CONS-ATTRIBUTE-DRIFT`).
- **Assurance path guard.** `roadster assure` refuses any path containing a `demo` directory component. Run it from a checkout path without that name, or copy the inputs out first.
- **Coverage reads the extraction file.** `roadster run` writes `artifacts/e2e/extraction.json`, which `roadster assure` reads by default for the coverage certificate.

## Screenshots

| File | Where | What it shows |
|---|---|---|
| `shots/finding-detail.png` | `docs/submission/demo/shots/` (159,614 bytes) | Finding detail, evidence pair, skeptic checks, review controls, MACHINE-GENERATED band, SYNTHETIC watermark |
| `shots/accuracy.png` | `docs/submission/demo/shots/` (87,291 bytes) | Accuracy page in the "Not scored" state (captured before scoring; not regenerated) |
| `workbench.png` | `artifacts/demo/shots/` (1,034,729 bytes, over 1 MB, not committed) | Findings workbench |
| coverage | not captured | Coverage page crashes (see Known issues) |

Regenerate from `ui/` with `node scripts/demo-shots.mjs` (starts the API and the UI on ports 18766 and 5173, writes to `artifacts/demo/shots/`).
