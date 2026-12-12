# UI map: HTML template sheets to Roadster screens

Updated 9 Dec 2026: spine cut (D-33); the workbench count and the coverage headline are being bound to the API (P4-22, P4-23).

Status: P4-01. Source: `docs/HTML Template.html` (`data-sheet` and `aria-label` only) and `contracts/openapi.yaml` with `contracts/schemas/core.schema.json`.

Decision rules:
- **KEEP**: bound to a real API route. The route is named.
- **MERGE**: its content becomes a part of another KEEP sheet (named).
- **CUT**: no route or data in the contracts, or out of scope. The reason is named.
- **ADD**: a screen or state the product needs that no template sheet covers.

Notes:
- The template has **34** `data-sheet` values (1 to 34). TODO P4-01 says 25; all 34 are classified here.
- Every template sheet is static: no form controls, no progress elements. Controls come from the kit (`ui/src/components/kit`), not from the template.
- Template copy is never shown as product data (D-03, P-16). Unbound fields read "not reported".
- Dashes in aria-labels are shown as em dashes.

## Typography (P4-03, G-9)

The template names **seven** families. The product self-hosts **six**, all bundled locally with no
network request at run time (D-02):

| Family | Used for | Bundled as |
|---|---|---|
| Bowlby One | display headings, sheet titles | `@fontsource/bowlby-one` |
| Hanken Grotesk | body, buttons, table text | `@fontsource/hanken-grotesk` (400/600/700) |
| IBM Plex Mono | chainages, values, citations | `@fontsource/ibm-plex-mono` (400/500) |
| Happy Monkey | margin notes, captions | `@fontsource/happy-monkey` |
| Lilita One | stamp and label lettering in the sheet canvas | `ui/src/design/fonts/LilitaOne-Regular.ttf` |
| Inter | interface body fallback | `@fontsource/inter` (400/600/700) |

Not adopted: **Abril Fatface** and **Caladea**, named in the template but used nowhere in the
workbench. That is the whole difference between the template's seven and the product's six.
Mixing rule kept: at most three families on one screen (display or stamp, interface, figures);
the note face never carries data. Imports live in `ui/src/design/fonts.ts`.

## ADD: needed screens and states with no template sheet

| ID | Screen or state | Bound to | Reason |
|---|---|---|---|
| A1 | Intake job progress (live stages and percent) | `POST /api/projects/{project_id}/run`, `GET /api/jobs/{job_id}` (`JobProgress.stage`, `percent`) | Sheet 7 is a static frame with no progress element. |
| A2 | Per-file document type confirmation | `PUT /api/projects/{project_id}/package/files/{path}/type` | Sheet 6 has no type control. D-09 needs one; the next run uses this type. |
| A3 | Run failed (error code and message) | `GET /api/jobs/{job_id}` with `status: FAILED` and `error` | No sheet shows a failure state. |
| A4 | Unmapped headers and mapping | `GET /api/projects/{project_id}/unmapped-headers`, `POST .../unmapped-headers/map` | Used by `ui/src/pages/unmapped`; no template sheet. |
| A5 | Data-mode banner (REAL only) | `GET /api/meta` (`mode`) | The product runs in REAL mode only (PLAN D-41); the banner shows REAL. |

## Sheet decisions (34 sheets)

| Sheet | aria-label | Decision | Route, merge target, or reason |
|---|---|---|---|
| 1 | The drafting table | KEEP | Home. `GET /api/meta`, `GET /api/projects` |
| 2 | How a DPR is read | CUT | Static explainer copy; no route or data. Template copy is not shown (P-16). |
| 3 | Workspace dashboard | KEEP | Workspace list. `GET /api/projects`; new workspace `POST /api/projects` |
| 4 | New workspace — Identify | KEEP | Create workspace. `POST /api/projects` |
| 5 | New workspace — Add package | KEEP | `POST /api/projects/{project_id}/import` (local folder, local mode) or `POST /api/projects/{project_id}/package` (zip upload) |
| 6 | New workspace — Review | KEEP | Package review: file list and readability from `PackageManifest` (returned by `POST .../package`); per-file type via A2 (`PUT .../package/files/{path}/type`) |
| 7 | Processing DPR | KEEP | Run and progress. `POST /api/projects/{project_id}/run`, `GET /api/jobs/{job_id}`; see A1 and A3 |
| 8 | Workspace overview | MERGE | Into 10 (Observation register): counts strip above the findings list, from `GET /api/projects/{project_id}/findings` |
| 9 | Document package | MERGE | Into 6 (package review): same file list |
| 10 | Observation register | KEEP | Findings list with filters. `GET /api/projects/{project_id}/findings` (`severity`, `verdict`, `rule`, `status`, `q`) |
| 11 | Span count review | MERGE | Into 12 (Finding detail): a finding type, shown in the detail |
| 12 | Observation confirmed | KEEP | Finding detail: `GET /api/findings/{finding_id}`; review actions `POST /api/findings/{finding_id}/review`; evidence `GET /api/evidence/{claim_id}/crop` and `.../cells`; refutation tests T1 to T7 |
| 13 | Full-page source evidence | MERGE | Into 12: full-page view of the evidence crop (`GET /api/evidence/{claim_id}/crop`) |
| 14 | Difference explained | MERGE | Into 12: verdict `LEGITIMATE_DIFFERENCE` and review reason `LEGIT_DIFFERENCE` |
| 15 | Authority conflict | MERGE | Into 12: verdict `AUTHORITY_CONFLICT` |
| 16 | Chainage — design | CUT | Cut for this submission (PLAN D-33); the public set cannot show it honestly yet. Route `GET /api/projects/{project_id}/chainage-spine` stays in the contracts. |
| 17 | Chainage — existing | CUT | Cut with 16 (PLAN D-33): it was the existing-basis view of the same spine. |
| 18 | Coverage record | KEEP | Coverage per rule and unread units. `GET /api/projects/{project_id}/coverage` |
| 19 | Rule registry | KEEP | Rule list. `GET /api/rules`; restore `POST /api/rules/{rule_id}/restore` |
| 20 | Rule demoted | MERGE | Into 19: rule `status` `ADVISORY_ONLY` or `DISABLED`, with the restore action |
| 21 | Assurance and misses | KEEP | Scoreboard and detail. `GET /api/assurance/scoreboard`, `GET /api/assurance/detail`. Recall is shown as not measured unless a labelled set exists. |
| 22 | Reports and exports | KEEP | `GET /api/projects/{project_id}/export?kind=letter` (PDF) and `?kind=workbook` (XLSX) |
| 23 | Presenter controls | CUT | No route or data field in the contracts; presenter mode is not a product function. |
| 24 | Review — Follow-up | MERGE | Into 12: review status `FOLLOW_UP` via `POST /api/findings/{finding_id}/review` |
| 25 | Review — Not useful | MERGE | Into 12: review status `NOT_USEFUL` with a reason code; feeds precision (`/api/assurance/*`) and rule demotion |
| 26 | Review — Resolved | MERGE | Into 12: review status `RESOLVED` |
| 27 | Draft letter | MERGE | Into 22: the letter export (`kind=letter`) |
| 28 | Workbook preview | MERGE | Into 22: the workbook export (`kind=workbook`); the XLSX is the output, no separate preview route |
| 29 | Valley approach summary | CUT | No such field or concept in `contracts/`; the text would be template copy. |
| 30 | Refutation record | MERGE | Into 12: refutation tests T1 to T7 and their outcomes |
| 31 | Manual inspection | CUT | No such state in the contracts. Abstentions (`INCONCLUSIVE`, `UNREADABLE`) show in 10 and 18. |
| 32 | Run paused | CUT | `JobResponse.status` is `QUEUED`, `RUNNING`, `COMPLETED` or `FAILED`; there is no paused state. Failure is A3. |
| 33 | Blind-first assessment | CUT | Blind-first audit mode is a PLAN §5 "could" item; no route or contract field. |
| 34 | Empty dashboard | MERGE | Into 3: the empty state of the workspace list (`GET /api/projects` returns an empty list) |

## Counts

- KEEP: 12 (sheets 1, 3, 4, 5, 6, 7, 10, 12, 18, 19, 21, 22)
- MERGE: 14 (sheets 8, 9, 11, 13, 14, 15, 20, 24, 25, 26, 27, 28, 30, 34)
- CUT: 8 (sheets 2, 16, 17, 23, 29, 31, 32, 33)
- ADD: 5 (A1 to A5)
- Total sheets: 34 (KEEP + MERGE + CUT)
