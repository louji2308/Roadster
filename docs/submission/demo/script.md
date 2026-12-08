# Roadster demo walkthrough (synthetic seed 0)

Length: about 6 minutes. Everything shown is SYNTHETIC. Numbers below were measured on 2026-12-08
at `main` `ecb2570`; the command named beside each one produced it. Re-run the commands before
recording; if a number changes, change the script. Current facts: `docs/CURRENT-STATE.md`.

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

On a warm checkout, the later steps may show `cached`. Say: two documents abstained. The system says so rather than guessing. 105 claim slots were empty.

## 3. Findings in the workbench (1 min)

Open **Workbench** (`/workbench`). The list shows 66 findings, all labelled SYNTHETIC with the MACHINE-GENERATED band.

```
GET /api/projects/SYN-PROJECT-01/findings
→ 66 items · severity MAJOR 64, ADVISORY 1, MINOR 1 · verdict CONFLICT 65, INCONCLUSIVE 1
```

Say: a CONFLICT means two sources disagree and the code does not decide which governs. INCONCLUSIVE means the system abstained. Note the volume: 37 of the 66 are `CHAIN-NON-MONOTONIC`, a chainage-order check. Officers will want to filter those; the workbench search and filters do that.

## 4. One finding, with evidence and review (2 min)

Open the finding `CONS-CHAINAGE-MISMATCH` (the only item of that rule in the run; its full id is in the URL). Use the finding detail page; do not quote values from earlier runs.

Walk the page top to bottom:

1. **Evidence pair.** Two extracted cells, one from each document, with document, revision and location (page and bounding box). Values are copied from the source, not inferred.
2. **Suggested action.** Descriptive, not a verdict: the officer confirms the governing value and corrects the document that disagrees.
3. **Governing source and provision.** The system does not name a governing source it cannot cite. Here it cannot decide which document governs, and it says that.
4. **Skeptic checks.** Refutation tests run before the finding was shown. Each test shows CLEARED or NOT_APPLICABLE; no test in this run returns REFUTED.
5. **Confidence.** Shown as raw (uncalibrated) confidence: calibration is not shipped. Confidence never changes severity.
6. **Officer review.** Confirm finding, Not useful (needs a reason), Save review. Show the review controls; do not claim beyond what the UI displays.

Do not claim this is a real defect. It is a seeded synthetic one, and the scoreboard (step 6) says whether the system found it.

## 5. Coverage certificate (45 s)

Coverage is the answer to "what did you not read?". Use the API, because the coverage page in the UI is not re-verified for this check (see Known issues):

```
GET /api/projects/SYN-PROJECT-01/coverage
→ read the eligible, checked, unassessed and reviewed counts and the unreadable pages from the response
```

Say: unreadable pages are named, never hidden. The 2 abstained documents from step 2 are part of the coverage picture.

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

Also from the same file: 3 false positives, 9 false negatives, and 65 raised in the scored set. Say the hard-negative result out loud: one hard negative (H05) is not silent.

Say the misses out loud. The 9 misses are: D05-01, D08-01, D09-01, D12-01, D16-01, D16-02, D17-01, D17-02, D19-01. Recall is 14 of 23 seeded defects, and the interval is wide because the seed is small.

**Important:** the scoreboard is produced by `roadster assure`, which writes to disk. The **Accuracy** page shows the scored figures only after that run has written the scoreboard; before it, the page shows "Not scored". The `/api/accuracy` endpoint returns `accuracy: null` until a recorded run is scored. Say this, and read the numbers from the assure output, not from the page.

## 7. Rules page and the circuit breaker (45 s)

Open **Rules** (`/rules`).

Say: a rule that officers mark Not useful 6 times is demoted to ADVISORY automatically (`DEMOTE_AFTER = 6` in `roadster/circuit/breaker.py`). Every change is logged and reversible. Demotion changes the officer-facing tier only; severity still comes from policy.

Do not quote the provenance of the rules shown on this page. `GET /api/rules` returns a mock set (provenance A 3, B 1). The registry files under `registry/rulecards/` all carry provenance C (see Known issues).

## 8. Exports (30 s)

From the workbench or the exports page, export:

```
GET /api/projects/SYN-PROJECT-01/export?kind=letter
GET /api/projects/SYN-PROJECT-01/export?kind=workbook
```

Say: exports are labelled MACHINE-GENERATED — FOR OFFICER REVIEW. The letter export is a SYNTHETIC placeholder in this prototype; it approves nothing.

## Close (15 s)

One sentence: this run found 14 of the 23 seeded defect IDs and missed 9, and it reports its misses and its unread pages rather than hiding them.

## Known issues to disclose on camera

- **Coverage page in the UI is not re-verified for this check.** An earlier note said it throws on render. Use the API for coverage (step 5).
- **Accuracy page needs a scoring run.** Until `roadster assure` has written the scoreboard, the Accuracy page shows "Not scored" (step 6).
- **Finding counts reconcile.** The run writes 66 findings. Assure scores 65 of them (CONFLICT, raised); the other is INCONCLUSIVE and is not scored.
- **Assurance path guard.** `roadster assure` refuses any path containing a `demo` directory component (`roadster/assure/paths.py`). Run it from a path without that name, or copy the inputs out first.
- **Coverage reads the extraction file.** `roadster run` writes `artifacts/e2e/extraction.json`, which `roadster assure` reads by default for the coverage certificate.
- **Rules provenance.** The Rules page shows a mock set; the registry files are provenance C.

## Screenshots

| File | Where | What it shows |
|---|---|---|
No screenshot files are tracked on `main` (checked 2026-12-08). Any screenshot used on camera must be regenerated first.

Regenerate from `ui/` with `node scripts/demo-shots.mjs` (starts the API and the UI on ports 18766 and 5173, writes to `artifacts/demo/shots/`). The script lives at `ui/scripts/demo-shots.mjs`; this was not run in the 2026-12-08 check.
