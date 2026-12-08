# Current state of Roadster

Single source for report-writing agents. Measured 2026-12-08 at `origin/main` `ecb2570`
(`ecb25700fe53c59661dbf7aa5197a00378876eed`). Where other markdown disagrees, this file wins.
`orchestration/` and `docs/reports/` are historical records.

Prototype; confers no right or preference in any NHAI procurement.

## Status

Roadster is a local-first prototype that validates highway DPRs and presents machine-generated
findings for officer review. It does not approve documents.

- The synthetic seed-0 package runs end to end: ingest, extract, ledger, engines, Skeptic and
  assurance. The run produces 66 findings: 65 `CONFLICT` and 1 `INCONCLUSIVE`.
- Uploading a DPR zip, running the pipeline on it, and exporting PDF letters and XLSX workbooks
  are on `main`. PDF evidence crops are on `main`; workbook evidence has no crop.
- Of the 23 seeded defect IDs in seed 0, 14 are detected and 9 are missed (7 of 19 families).
  H05, a hard negative, is not silent.
- Calibration is not shipped. Confidence is raw.
- The deployed Vercel demo is synthetic and read-only. It does not run the pipeline.
- Sample material is kept out of the repository by policy and ignore rules; this pass did not
  scan git history for it. The real-document benchmark is human-only.

## What is built on main

| Area | Path(s) |
|---|---|
| CLI | `roadster/cli.py`: `doctor`, `serve`, `demo`, `synth`, `run`, `assure`. Makefile `sample-*` targets are for the human. |
| Ingest, extraction, ledger, matching | `roadster/{ingest,extract,ledger,match}/` |
| Engines, Skeptic | `roadster/engines/` (arithmetic, chainage, consistency, BOQ, workbook, KMZ, extra_a/b); `roadster/skeptic/` |
| Assurance, synthetic generator | `roadster/assure/`, `roadster/synth/`, `fixtures/synthetic/seed-0/`, `tools/advisory_adjudication.py`, `tools/diagnose_defects.py` |
| Workspace upload, run, crops, exports | `roadster/workspace/`, `roadster/render/`, `roadster/export/` |
| API (21 operations, contract 1.1.0) | `roadster/api/app.py`, `contracts/openapi.yaml` |
| Workbench UI | `ui/src/pages/` (landing, intake, workbench, finding detail, coverage, accuracy, rules, spine, unmapped, exports) |
| Deployment entry | `api/index.py`, `vercel.json` |

## What is not built

State these plainly. Do not describe any item below as working.

- **Blind-first audit.** No engine or API data. `/blind-first` is a placeholder that reports "not run".
- **Completeness rules, closure tracker, residual-defect estimate, peer-outlier analysis.** Grep of
  `roadster/` finds no implementation.
- **Calibration.** `artifacts/calibrator.json` does not exist; raw confidence is retained.
- **D16 (sheet gap, empty slide).** No engine emits its rule IDs.
- **D17 and D19.** Engines exist but get no matching claims on seed 0.
- **OCR, vision (VLM), GPU path, Docling fallback, AWS sealed-zone deployment.** Roadmap only.

## Measured results (seed 0, SYNTHETIC, 2026-12-08)

Commands at `ecb2570`:

1. `uv run roadster run --seed 0` (exit 0): 11 documents, 9 read, 2 abstained; 619 claims, 105
   empty; 74 candidates; 66 findings. Steps extract, ledger, engines and skeptic reported `cached`,
   so this is not a cold run.
2. `uv run roadster assure --findings artifacts/e2e/findings.json --manifest fixtures/synthetic/seed-0/manifest.json --extraction artifacts/e2e/extraction.json --out <temp dir>` (exit 0): run `run-a0c8b0135600`.
3. `uv run python tools/advisory_adjudication.py` (exit 0).
4. `uv run python tools/diagnose_defects.py` (exit 0).
5. `uv run roadster synth --check --seed 0` (exit 0): 11 documents, 327 anchors, 23 defects.

| Measure | Count | Value | Notes |
|---|---|---|---|
| Findings | 66 | | 65 CONFLICT, 1 INCONCLUSIVE (BOQ-DUPLICATE, D12) |
| Raised (CONFLICT or NON_COMPLIANT) | 65 | | 19 mapped to a family, 46 advisory |
| Survived Skeptic (no REFUTED outcome) | 65 of 65 | | refutation outcomes over all findings: CLEARED 265, NOT_APPLICABLE 197, REFUTED 0 |
| Confirmed | not defined | | the Skeptic has no "confirmed" state; `CONFIRMED` is a human review status |
| Recall (scorer B, anchor match) | 14 / 23 | 60.87% | Wilson 95% 0.4079–0.7784 |
| Precision (scorer B, page-level anchor) | 16 / 19 | 84.21% | Wilson 95% 0.6243–0.9448; upper-bound style |
| Source-validated precision (A) | 1 / 65 | 1.54% | VALID 1, INVALID 37, DUPLICATE 4, INCONCLUSIVE 23 |
| Evaluation coverage (A) | 42 / 65 | 64.62% | decided = VALID + INVALID + DUPLICATE |
| Scorer false positives | 3 | | mapped raised findings with no anchor (`overall.unmatched_raised`) |
| Scorer false negatives | 9 | | D05-01, D08-01, D09-01, D12-01, D16-01, D16-02, D17-01, D17-02, D19-01 |
| Hard negatives silent | 6 / 7 | 85.71% | **H05 is not silent** (one EDITION-CITATION finding shares its anchor) |
| Severity of findings | | | MAJOR 64, MINOR 1, ADVISORY 1 |

Advisory (46): CHAIN-NON-MONOTONIC 37, PREC-AMBIGUOUS 3, six single-rule findings.

Families not detected: D05, D08, D09, D12, D16, D17, D19 (7 families, 9 IDs). D02 is detected
(`PREC-NUMERAL-WORDS`, CONFLICT). D12 emits one INCONCLUSIVE finding. D08 and D09 emit no finding.
The diagnose output matches 14 of 23 defect IDs.

## Tests and contract

- `uv run pytest tests -q -p no:warnings`: exit 0, 789 tests collected, 7 min 49 s. The captured
  output lacked the final summary line, so the pass count is recorded only as "exit 0".
  `uv run ruff check .`: all checks passed. Playwright e2e: not re-run.
- `contracts/VERSION` is `1.1.0`; `contracts/openapi.yaml` is version 1.1.0 with 21 operations.
- Tracked `submission/roadster-source.zip`: source commit `49e5993` (predates upload and export),
  627 entries, sanitisation PASS. Its fresh-clone test recorded NOT PASSING. Not re-tested.

## Deployment

- Vercel project `louji2308-7257s-projects/roadster`, Git-connected to `louji2308/Roadster`,
  production branch `main`.
- Production domain: `https://roadster-louji2308-7257s-projects.vercel.app`. It is a Deployment
  Protection Exception set by the owner. Measured 2026-12-08: `/` and `/api/meta` return `200`;
  `/api/meta` reports `SYNTHETIC`. The alias currently points at deployment
  `roadster-rcetjnmvg-louji2308-7257s-projects.vercel.app`.
- Per-deployment URLs and preview URLs stay protected by Vercel SSO (`302`). This is expected.
- No custom domain is configured. The only production address is the `vercel.app` domain above.
- Deployed mode (`ROADSTER_DEPLOY=1`, set in `api/index.py`) is synthetic only. Package upload,
  import and run return 403 `DEPLOY_READ_ONLY`. Reviews are written to `/tmp` and can disappear.

## Confidentiality controls

- Strict Mode S: the sample lives only under `$ROADSTER_PRIVATE/sample/`, outside the repository
  and worktrees. Agents must not open it.
- Path-only `git check-ignore` (2026-12-08) confirms `Demo/`, `.private/`, `docs/sample/`,
  `data/public/` and `artifacts/` are ignored. `roadster/api/deploy.py` refuses private paths in
  deployed mode; `roadster/assure/paths.py` refuses a `demo` path component.
- Synthetic outputs carry `SYNTHETIC`; findings carry the MACHINE-GENERATED band.
- This pass read only synthetic seed-0 outputs and structure-only summaries. Nothing under `Demo/`,
  `docs/sample/` or `data/public/` was opened.

## Known issues

1. **H05 hard negative is not silent.** The tests that pass do not cover the H05 citation pair
   (`docs/submission/precision.md`).
2. **Seven families missed.** D16 has no rule. D17 and D19 engines get no matching claims: the run's
   619 claims include no `workbook_cell` and no placemark. D05 has no `EXISTING`-basis claim
   (UNKNOWN 479, DESIGN 140, EXISTING 0). D08 and D09 produce no finding.
3. **MAJOR severity without primary-sourced rules.** All four rule cards in `registry/rulecards/`
   have provenance C (one ADVISORY_ONLY, three DISABLED), yet the run has 64 MAJOR findings.
   AGENTS §2.2 says only primary-sourced rules may raise Critical or Major. See open decision 2.
4. **API rule list is mock data.** `GET /api/rules` returns four hard-coded rules with provenance
   A 3 and B 1 (`roadster/api/mock.py`). The registry YAML says C for all four.
5. **Source-validated precision is low.** 37 of 65 raised findings are INVALID, all
   CHAIN-NON-MONOTONIC. The scorer (B) is page-level and upper-bound.
6. **Calibration audit: NEEDS WORK.** Raw scores are all 0 or 1, calibrated ECE is degenerate,
   and labels depend on verdict.
7. **KMZ engine uses float internally** for geometry (`roadster/engines/kmz/engine.py`, disclosed).
   AGENTS §2.2 forbids float for quantities and chainage.
8. **Not re-verified:** Playwright e2e, coverage-page UI behaviour, and a cold (uncached) run.

## Open decisions for the owner

1. **Notice deadline.** The owner states Mon 14 Dec 2026, 11:00 IST. The Notice PDF was not re-read.
   `AGENTS.md` §0 is updated to the same date.
2. **MAJOR severity.** Decide whether the 64 MAJOR engine findings may stay MAJOR without
   primary-sourced rule cards, or be demoted until sources are recorded.
3. **H05.** Decide whether to fix the EDITION-CITATION rule or the H05 hard-negative expectation.
4. **Production domain.** No custom domain is configured. Decide whether to add one, or publish
   the `vercel.app` URL as the demo address.
5. **Public repository.** `docs/submission/deploy.md` records the repository as public, per the
   owner. AGENTS §2.1.7 requires explicit approval and a confidentiality scan. Confirm both.
6. **Lane reports.** The 19 reports under `docs/reports/` are approved records (AGENTS §7.9). This
   pass added only a historical banner and did not change their text. Confirm that is acceptable.
7. **Mock rules in the API.** Decide whether `GET /api/rules` should read the registry instead of
   `roadster/api/mock.py`.
