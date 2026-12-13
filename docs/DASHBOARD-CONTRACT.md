# Dashboard additions: contract and work split (P12, PLAN D-64)

Status: 13 Dec 2026. Owner request: show the findings in a DPR more in the dashboard. This file is the one
document for the topic (D-12). It is the brief each implementer works from.

## Rules that apply to every piece

1. **Real values only.** Every number, label and state on screen comes from an API response of the stored run. No constant stands in for data, no sample text, no placeholder rows, no "demo" state (AGENTS §2.3, PLAN D-03). A value the API does not give reads `not reported` (the `NOT_REPORTED` constant in `ui/src/pages/matrix/structureMatrix.ts`).
2. **Code decides.** The UI adds nothing up that the server already summed, and computes no compliance, severity or arithmetic. It may group, sort and link what the server returns.
3. **Abstain visibly.** A missing run, a failed request and an empty result each have their own `StatePanel` state, as the Coverage page does (`useProjectResource`: loading, error, not-run, empty, ready).
4. **Marking.** Each new screen or panel that shows findings carries `MACHINE-GENERATED — FOR OFFICER REVIEW` (the `StampBand` in the kit, or the existing page stamp). Confidence is a level, never a percentage.
5. **Design.** Use the kit in `ui/src/components/kit` and the tokens in `ui/src/design`. `python tools/design_lint.py ui` and `pnpm exec tsc --noEmit` must pass.
6. **No sample content.** Nothing in code, tests, comments, commits or reports quotes a document from `~/roadster-private/`. Do not read that folder.

## API contract (added in 2.3.0, already in `contracts/openapi.yaml`, `contracts/models.py`, `ui/src/api/types.ts`, `ui/src/api/client.ts`)

Do not edit these four files. If the contract is wrong, say so in the report.

- `GET /api/projects/{project_id}/overview` → `RunOverviewResponse` (client `getOverview`).
  - `counts`: the run's stored counts. `coverage`: sums of the per-rule coverage records (`eligible`, `checked`, `unassessed`, `abstained`).
  - `by_severity`: four entries in the order CRITICAL, MAJOR, MINOR, ADVISORY, zero included. `by_verdict`: six entries in the verdict order of the contract, zero included. `by_family`: only families with a finding, sorted by key.
  - `documents`: one entry per document read, with `label` (file name only), `document_type`, `revision`, `lineage_id` (shared by documents that are revisions of one another), `findings` (number of findings whose evidence cites the document), `pages_read`, `pages_unread`.
  - `abstentions`: the number of abstention records. `abstentions_recorded` is false for a run stored before abstentions were kept; the UI then shows "not recorded" where it would show the count, never 0.
- `GET /api/projects/{project_id}/abstentions` → `AbstentionsResponse` (client `getAbstentions`). `recorded` is false for a run stored before abstentions were kept: the UI says so and asks for a new run; it never shows "0 abstentions" in that case. Each item has `rule_id`, `reason` (the engine's own words), `claim_ids`, `pdf_claim_ids` (the claim ids anchored on a PDF page: only these get an evidence crop) and `doc_ids`.
- Existing: `listFindings`, `getFinding`, `getCoverage`, `getChainageSpine`, `getEvidenceCrop`.

## Work packages

Each package is done by one implementer in its own worktree. The files named are the only files that package may create or change.

### W1 Backend: overview and abstentions (Python)

Files: `roadster/workspace/view.py`, `roadster/api/app.py`, new `roadster/workspace/overview.py`, new tests `tests/api/test_overview.py` and `tests/api/test_abstentions.py`.

- `build_view` stores the abstentions it already reads (`abstentions.json`, `skeptic-abstentions.json`) in the view payload under `abstentions`, with claim ids scoped the way `build_view` scopes all claim ids, and each item's `doc_ids` taken from the cited claims' anchors (sorted, unique). `WorkspaceView` gets `abstentions: list[AbstentionRecord]` and `abstentions_recorded: bool`; `_decode_view` sets `abstentions_recorded` false when the stored payload has no `abstentions` key.
- `overview.py` builds `RunOverviewResponse` from a `WorkspaceView`: counts from `view.counts`; coverage sums from `view.coverage`; findings grouped by severity, verdict and family; per-document findings from the distinct `doc_id` of each finding's `evidence_pair`; `label` is the base name of the document path in `view.documents`, never a folder; `document_type` and `revision` from `view.run_record["inputs"]`; `lineage_id` from `roadster.match.lineage.lineage_groups` over the readable inputs; pages from `view.units` (`unit == "page"`).
- Both routes follow the pattern of `get_coverage` (`require_project`, `blocked`, 409 for no run).
- Tests build a stored run in code with `tests/api/seeding.py` (inline inputs, never shown as results) and check: counts sum to the finding count, zero-valued severities and verdicts are present in contract order, `label` has no path separator, `recorded` is false for a view without the key, claim ids in abstentions match the scoped ids of the claims, and the not-run case returns 409.
- Run: `ruff check`, `mypy roadster`, `python tools/contract_check.py`, `python -m roadster.api.generate_client --check`, the two new tests and `tests/api`, `tests/unit`, `tests/pipeline`.

### W2 Run overview strip (UI)

Files: new `ui/src/pages/workbench/RunOverview.tsx`, new `ui/src/pages/workbench/runOverview.css`; one import and one element in `ui/src/pages/workbench/FindingsWorkbenchPage.tsx`.

- Shown above the findings list. Data: `getOverview` for the same workspace the list uses.
- Content: totals (findings, documents read of attempted, pages read of read plus unread, checked of eligible, abstentions); a bar of findings by severity and a bar by verdict; findings by family; findings per document (label, document type, revision). Counts come straight from the response; a bar's width is the count divided by the total, computed in the component and drawn from the server's number.
- A segment of the severity or verdict bar is a button: it sets the existing workbench filter (`severity`, `verdict`, `rule`) the way the filter selects do. A family entry filters by rule only if the server's family key equals a rule id the list already offers; otherwise it is plain text.
- States: loading, error with retry, not-run, empty (no findings: say so and show the coverage line, so an empty run is not mistaken for a clean one).

### W3 Abstentions panel (UI)

Files: new `ui/src/pages/coverage/AbstentionsPanel.tsx`, new `ui/src/pages/coverage/abstentions.css`; one import and one element in `ui/src/pages/coverage/CoveragePage.tsx`.

- Heading "What was not concluded". Data: `getAbstentions`. Groups items by `rule_id`, then by identical `reason`, with a count and the documents (use `getOverview` labels for `doc_ids`; fall back to the id).
- Each item expands to its claim ids; each claim id links to its evidence view the way the finding detail opens evidence (`getEvidenceCrop` through the existing `EvidenceCrop` component) only when the claim is a PDF page; otherwise show the id as text.
- `recorded` false: show a `StatePanel` saying the run predates abstention records and a new run is needed. Zero items with `recorded` true: say that no engine abstained.
- Copy states that an abstention is not a clean result.

### W4 Matrix with findings (UI)

Files: `ui/src/pages/matrix/MatrixPage.tsx`, `ui/src/pages/matrix/structureMatrix.ts`, new `ui/src/pages/matrix/matrixFindings.ts`, new `ui/src/pages/matrix/matrix.css` (or the existing coverage css, do not edit `coverage.css`).

- Data: `getChainageSpine`, `listFindings` and `getOverview`, all for the same workspace.
- Column header: the document `label`, with `document_type` and `revision`; documents with the same `lineage_id` carry a chip "revision series" and are placed next to each other, ordered by `revision` text.
- A cell whose claim id appears in a finding's `values[].claim_id` is marked in conflict, shows the finding's severity and links to `/findings/{id}`. A cell that is empty in a row where a finding with `rule_id` `STRUCT-MISSING` cites a claim of that row reads "not reported" plus the note "listed in <label>; see finding <short id>" with a link. An empty cell with no such finding stays plain "not reported". The UI never states that a structure is missing from a document on its own.
- A filter above the table: all rows, only rows with a finding, only rows with a not-reported cell. Counts shown beside each filter come from the rows.
- Existing behaviour of `buildStructureMatrix` stays; add the finding data around it.

### W5 Read-method badge on evidence (UI)

Files: new `ui/src/api/readMethod.ts`, new `ui/src/components/evidence/ReadMethodBadge.tsx`, `ui/src/components/evidence/FindingEvidence.tsx`, `ui/src/components/kit/EvidencePair.tsx`, new `ui/src/components/evidence/readMethod.css` (or the kit's existing css; do not edit shared tokens).

- `readMethodOf(anchor: Anchor)` returns `{ label, level: 'HIGH' | 'MEDIUM' | 'LOW', note }` from the anchor's `extractor` and `confidence`. This table is the one place the mapping lives, with the three confidence constants named after the backend (`EXACT_TEXT` 1.0, `TEXT_WITHOUT_POSITION` 0.8, `INFERRED_GRID` 0.6; `roadster/ledger/confidence.py`):

  | extractor | confidence | label |
  |---|---|---|
  | `pdfplumber` | 1.0 | PDF text, position known (an anchor whose page position has no area reads "PDF text, no position recorded", and any HIGH level drops to MEDIUM) |
  | `pdfplumber` | 0.8 | PDF text, position not known |
  | `pdfplumber` | 0.6 | Inferred grid: the page has no ruling and the table was read from how words line up |
  | `pdfplumber-text` | any | PDF prose sentence |
  | `title-block` | any | Drawing title block |
  | `openpyxl` | any | Workbook cell |
  | `kml` | any | Map placemark |
  | an OCR extractor | any | OCR read (find the exact extractor strings in `roadster/pipeline/extract.py`, `_ocr_read_claims`, and match those; do not guess) |
  | anything else | any | the extractor string as given, level LOW |

  Level: HIGH at confidence 1.0, MEDIUM at 0.8 or above, LOW below. A `pdfplumber` confidence not in the table keeps the generic label "PDF text" and its level by the rule above. The badge shows the label and the level word; the note (one sentence) is the badge's title text. The level is a category, never a percentage.
- `EvidencePair` panels show the badge for each side. The existing `basis` line stays.
- The `basis` line no longer prints the numeric read confidence (confidence is a level, AGENTS §2.7); it keeps extractor and revision. The level is the badge.
- The finding detail's refutation chips and facts are not changed.

## Reports each implementer returns

1. Files created or changed (paths).
2. What each does, in the terms above, with the API fields it reads.
3. Commands run and their results, copied from the terminal (type-check, design lint, tests; or "could not run" with the error).
4. Anything in the brief that was unclear, wrong, or not done, and why. A step not done is stated, not hidden.
5. Whether any value on screen is not read from the API (the answer must be none).

## Not in this package

Page-health strip, accuracy-page additions, review progress and the precedence ladder stay open (see the upgrade report of 13 Dec).
