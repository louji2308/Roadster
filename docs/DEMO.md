# Demo script (eight minutes)

Prototype; confers no right or preference in any NHAI procurement.

This script runs the real workflow on the reviewer's own DPR package. It names no sample file and shows no seeded, synthetic or template content. Every figure on screen comes from the run. If the run gives zero findings, say so and show the coverage page: zero findings is not evidence of a clean DPR (`docs/LIMITATIONS.md` §3).

Before recording, once: `make bootstrap`, then `cd ui` and `pnpm install` (README, step 1). Keep the package zip outside the repository.

| Time | Step | Screen | API route |
|---|---|---|---|
| 0:00–0:40 | 1. The stakes | none (speak) | none |
| 0:40–1:20 | 2. Start the app | terminals, then `/` | `GET /api/meta`, `GET /api/projects` |
| 1:20–2:40 | 3. Create a workspace, add the package | `/intake` | `POST /api/projects`, `POST /api/projects/{id}/package` |
| 2:40–3:20 | 4. Confirm each file's type | `/intake` (package review) | `PUT /api/projects/{id}/package/files/{path}/type` |
| 3:20–4:00 | 5. Run | `/intake` (processing) | `POST /api/projects/{id}/run`, `GET /api/jobs/{job_id}` |
| 4:00–5:50 | 6. Findings, one finding's evidence, the review | `/workbench`, `/findings/:id` | `GET /api/projects/{id}/findings`, `GET /api/findings/{id}`, `GET /api/evidence/{claim_id}/crop`, `POST /api/findings/{id}/review` |
| 5:50–6:30 | 7. Coverage per rule | `/coverage`, `/rules` | `GET /api/projects/{id}/coverage`, `GET /api/rules` |
| 6:30–7:10 | 8. Accuracy | `/accuracy` | `GET /api/assurance/scoreboard?project_id={id}` |
| 7:10–7:40 | 9. Export | `/exports`, `/exports/letter`, `/exports/workbook` | `GET /api/projects/{id}/export?kind=letter` and `?kind=workbook` |
| 7:40–8:00 | 10. Limitations | `docs/LIMITATIONS.md`, `docs/ACCURACY.md` | none |

## 1. The stakes (0:00)

Say: NHAI's notice asks for automated checks on DPRs, because review is largely manual, tends to be sample-based, and quantities and compliance are checked by hand against a changing body of references (`docs/Idea.md` §1, from the public notice). Roadster does not approve or reject a DPR. It shows evidence for an officer to review, and every machine finding is marked MACHINE-GENERATED — FOR OFFICER REVIEW.

## 2. Start the app (0:40)

Terminal 1, from the repository root: `uv run roadster serve`. The API listens on http://127.0.0.1:8000.

Terminal 2: `cd ui`, then `pnpm dev`. Open http://localhost:5173. On Windows, use two terminals; `make dev` writes its logs to `.private/logs/`.

Point at the mode banner: `GET /api/meta` reports REAL. On a fresh install `GET /api/projects` returns an empty list, so no workspace exists until the officer creates one.

## 3. Create a workspace and add the package (1:20)

On `/intake` (Identify), enter a workspace id and the project code. The code labels the exports. Route: `POST /api/projects`. A repeated id is refused with 409.

On `/intake` (Add package), choose the zip of the reviewer's own package. Route: `POST /api/projects/{id}/package` (multipart, field `file`). The response lists each file with its status: READABLE, UNSUPPORTED_FORMAT, NOT_A_DOCUMENT or PACKAGE_MANIFEST. Reload the page to show it was stored: `GET /api/projects/{id}/package`.

Say: a `manifest.json` inside the zip cannot set the mode, the document type or the identity (PLAN D-08).

## 4. Confirm each file's type (2:40)

On `/intake` (package review), set the type of each READABLE file. The types are REPORT, SCHEDULE_A to SCHEDULE_D, TCS_SCHEDULE, DRAWING, CURVE_WORKBOOK, COST_WORKBOOK, KMZ, SLIDES and OTHER. Route: `PUT /api/projects/{id}/package/files/{path}/type` with the body `{"type": ...}`.

A file that is not READABLE is refused (422, FILE_NOT_READABLE). Say: a file whose type is unconfirmed is flagged in coverage.

## 5. Run (3:20)

Start the run on `/intake` (processing). Route: `POST /api/projects/{id}/run` returns 202 with a job. The page polls `GET /api/jobs/{job_id}` for the stage and percent. The status is QUEUED, RUNNING, COMPLETED or FAILED. On FAILED, read out the error code and message.

Say: the run uses the types confirmed in step 4. If a type changes, run again. A second run while one is active is refused (409, RUN_IN_PROGRESS).

## 6. Findings, one finding's evidence, the review (4:00)

On `/workbench` (observation register), show the findings with severity, verdict, rule and status. Filter by severity, verdict, rule or status, or search: `GET /api/projects/{id}/findings` with `severity`, `verdict`, `rule`, `status` or `q`.

Open one finding at `/findings/:id`. Route: `GET /api/findings/{id}`. Show, in order:

- the two evidence anchors and the extracted values, each with its claim id;
- the source crop from `GET /api/evidence/{claim_id}/crop` (PDF page), or the workbook cells from `GET /api/evidence/{claim_id}/cells` (sheet anchor);
- the governing source and provision, or "not determined";
- the suggested action;
- the refutation tests T1 to T7 and their outcomes;
- the confidence level, HIGH, MEDIUM or LOW. Say it is a category, not a probability;
- the MACHINE-GENERATED band.

Record one review. Route: `POST /api/findings/{id}/review`. Use CONFIRMED, or NOT_USEFUL with a reason code (required: WRONG_VALUE_READ, LEGIT_DIFFERENCE, WRONG_GOVERNING_SOURCE, SUPERSEDED_PROVISION, DUPLICATE, OUT_OF_SCOPE or OTHER). RESOLVED and FOLLOW_UP are also accepted. Reload the page to show the review persisted.

If the register is empty, skip to step 7 and say why.

## 7. Coverage per rule (5:50)

On `/coverage`, show for each rule: eligible, checked, unassessed, reviewed, the unreadable pages by number, and blocked findings. Show the per-document rows, including the unconfirmed-type flag. Route: `GET /api/projects/{id}/coverage`.

Then `/rules`, route `GET /api/rules`. Show each rule's status (ACTIVE, ADVISORY_ONLY or DISABLED) and its provenance. Say: all four rule cards are provenance C. Provenance C is ADVISORY only, and three cards are DISABLED (`docs/LIMITATIONS.md` §2).

## 8. Accuracy (6:30)

On `/accuracy`, read the officer-verified precision for this run. It shows "none yet" until reviews are recorded; after that it shows the confirmed share of counted reviews with its Wilson 95% interval. Route: `GET /api/assurance/scoreboard?project_id={id}`.

Show the coverage counts and the runtime in seconds. Then read the recall line aloud: "Recall: not measured — no labelled set for this run". Say: recall is measured only when a labelled set exists in the private labels folder (`roadster/metrics/recall.py`).

## 9. Export (7:10)

On `/exports`, open the letter preview (`/exports/letter`) and the workbook preview (`/exports/workbook`). Download the letter: `GET /api/projects/{id}/export?kind=letter` (PDF). Download the workbook: `GET /api/projects/{id}/export?kind=workbook` (XLSX).

Show the MACHINE-GENERATED band on the letter. Open the workbook: it has sheets Findings, Coverage and Run, and the MACHINE-GENERATED marking is on the Findings sheet.

## 10. Close with limitations (7:40)

Show `docs/LIMITATIONS.md` and `docs/ACCURACY.md`. Say, in this order:

- Recall is not measured. Precision is "none yet" until officers record reviews on the run.
- The rule cards are provenance C. Provenance C is ADVISORY only, and three are DISABLED.
- Only text layers are read. There is no OCR, so a scanned page with no text layer is not read.
- No AI model runs at runtime. Confidence is a level, not a probability. AWS is not used.
- The public-document run gave zero findings. That is not evidence of a clean DPR.

End on the prototype line: "Prototype; confers no right or preference in any NHAI procurement."
