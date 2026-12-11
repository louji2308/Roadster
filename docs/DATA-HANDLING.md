# Data handling (Strict Mode S)

Prototype; confers no right or preference in any NHAI procurement.

This file states how the sample and the public documents are handled. The sample is the DPR material supplied for the hackathon. Nothing from it is described, quoted or summarised here (AGENTS §2.1). Items marked open are not yet done. AWS is not used.

## 1. Where the sample lives

- The sample stays on the reviewer's machine in `~/roadster-private/`. That is the default of `private_root()` in `roadster/privacy.py`; the `ROADSTER_PRIVATE` variable overrides it. The folder is outside the repository.
- Agents do not open sample content (decision D-16). The sample commands print counts, fixed labels and hashes only (`roadster/sample_cli.py`).
- The notice says the sample "shall not be shared, published or used for any other purpose" (`docs/Hackathon Notice.pdf`, page 3).

## 2. Never committed

Git ignores these paths (`.gitignore`):

| Rule | Lines | Covers |
|---|---|---|
| `.private/` | 2 | API state and pipeline output inside the repo |
| `submission/private-outputs/` | 3, 39 | sample-derived outputs |
| `Demo/NH*/`, `Demo/` | 5, 36 | sample folders |
| `data/public/` | 6, 42 | public documents and the MANIFEST |
| `artifacts/generated/` | 7 | generated artifacts |
| `docs/sample/` | 33 | human-supplied documents |
| `roadster-stage-*/`, `roadster-private/` | 37, 38 | staged sample copies and the private root |
| `$TEMP/`, `*.bundle` | 40, 41 | temporary folders and git bundles |

What these rules do not do:

- They stop `git add` from staging a path. A forced add gets past them. They do not scan git history. The history check (PLAN C-11) is not done. Open.
- `tools/check_confidentiality.py` is the scan tool. It was not run for this document.
- The API keeps its state in `.private/api-data` inside the repository, and the pipeline writes `.private/pipeline-run` there too (`roadster/api/store.py`, `roadster/pipeline/run.py`). Uploaded packages sit in that folder unless `ROADSTER_DATA_DIR` moves it. Open: AGENTS §4 says sample-derived material stays outside the repo.
- `roadster/sample_cli.py` writes sample-run outputs to `ROADSTER_PRIVATE/sample-run`, outside the repository (checked 11 Dec 2026).
- `data/public/` is gitignored, so `data/public/MANIFEST.csv` is not committed by git. Open decision for H.

## 3. Never sent out

- No code in `roadster/` or `contracts/` makes an HTTP or socket call (`docs/ARCHITECTURE.md` §8). The extraction child process refuses sockets (`roadster/extract/worker.py`).
- No hosted AI, OCR, LLM, vector or GPU service is used. No model SDK is imported.
- AWS is not used.
- The one network script, `tools/fetch_public.py`, downloads public documents. It does not touch the sample.

## 4. Not used for training or tuning

- The ML package was removed in commit `21c195d` ("ML removed"). There is no `roadster/ml` folder.
- Tests build their inputs in code (`tests/known_answers/builders.py`). Tests that touch the private root point it at a temporary folder (for example `tests/metrics/test_recall_statement.py`).
- The policy file says its thresholds are initial defaults and that no measured accuracy is implied (`policy/severity.yaml`).

## 5. Path guards

- `guard_path` in `roadster/privacy.py` refuses any path under `ROADSTER_PRIVATE` and any path with a directory named `Demo`. It runs on the local-folder import route (`roadster/api/app.py`, the `import` route). Tests: `tests/unit/test_privacy_guard.py`.
- In deployed mode, `refused_reason` in `roadster/api/deploy.py` also refuses `.private`, `demo`, `docs/sample` and `data/public`. Tests: `tests/api/test_deploy.py`.
- Limit: the guard checks paths the officer types. An uploaded zip is copied into the workspace and is not path-checked. This is expected, because the officer chose the file.

## 6. Public documents

Eleven PDFs are in `data/public/` (fetched 9 Dec 2026, or supplied by the owner on 11 Dec 2026; SHA-256 recorded in `data/public/MANIFEST.csv`):

- `r18_nhai_schedules_a_to_d.pdf`
- `r18_nhai_technical_schedules_a_d_h.pdf`
- `r18_nhidcl_modified_technical_schedules.pdf`

`docs/STATUS.md` (generated 9 Dec) covers the three R18 schedules. The manifest lists 14 rows: 11 PDFs with checksums, and 3 web pages that are not PDFs (NOT_PDF_text-html).

## 7. What leaves a run

- The sample command prints numbers, fixed labels and hashes only.
- The officer's letter and workbook are different. They contain DPR values, because each finding carries the literal values it compared (`roadster/api/store.py` search fields). Both carry MACHINE-GENERATED — FOR OFFICER REVIEW. They are written to the officer's export and are not committed. They must not be pasted into the repository, reports, screenshots or logs.

## 8. Open items

- Default data location is inside the repository (section 2). Decide whether to move it outside (H-05, D-17).
- Git history not checked for sample paths (PLAN C-11).
- The confidentiality scan has not been run for this document.
- Blind default for agents (D-16) and H-02 are unchanged.
