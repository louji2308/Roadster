Historical record. For current facts see docs/CURRENT-STATE.md.

# P1 / L1A — Extraction & ingest · worker report

**Worker:** opencode, tier T2 · **Branch:** `p1/L1A-extraction` · **PR:** #4 · **latest work commit:** `6058fb3`  
**Status:** Blocked — awaiting L1C merge and scope-check correction; not yet submitted to V.

## 1. What the lane had to deliver

Build local ingest and extraction for PDFs, workbooks, KMZ and presentations; retain evidence locations; report coverage and unreadable material; provide evidence rendering and a structure-only inventory. Measure synthetic PDF table-cell recall against L1C’s manifest. The lane also includes optional fallback, second-read and caching work.

## 2. Delivered

- `roadster/ingest/` — content hashing, format identification and explicitly supplied document type.
- `roadster/extract/` — PDF characters, words and ruled-table cells with locations and spans; workbook cells and formulas; KMZ placemarks; presentation text; a PDF table-cell claim adapter; and a bounded PDF cache with an optional second-reader hook.
- `roadster/extract/isolation.py` and `worker.py` — timed child-process entry points with proxy variables removed and a Python socket guard.
- `roadster/render/` — PDF evidence crops and workbook neighbourhoods.
- `tools/recon.py` — aggregate structure-only inventory.
- `tests/extract/` — synthetic extraction, isolation, rendering and recall tests.
- `docs/modules/extraction.md` — module behaviour and limits.

## 3. Verification evidence

| Command or check | Result |
|---|---|
| `python -m pytest -q tests/extract --ignore=tests/extract/test_recall.py` | **29 passed** |
| `ruff check .` | Passed |
| `mypy` | Passed; 42 source files checked |
| `make contract-check` | Passed |
| `test_recall.py` against an archived L1C branch in a temporary directory | Passed; measures manifest-anchored PDF cells |
| `make verify-lane LANE=L1A` | **Not passing:** L1C’s synthetic package is not yet on `main` |
| `python tools/scope_check.py --lane L1A` | **Not passing:** checker rejects L1A’s brace-pattern-owned paths |
| V’s independent verification | **Not run** |

## 4. Decisions taken inside the lane

1. Used the caller-supplied path resolver without changing the frozen contracts.
2. Emitted PDF **table cells**, not standalone words, as claims; standalone words remain extraction data.
3. Kept document type explicit rather than inferring contractual meaning from a filename.
4. Used bounded in-memory content-hash caching and an optional second-reader hook.
5. Used child-process timeouts and a Python socket guard; this is **not** an operating-system sandbox.

## 5. Gaps, deviations and follow-ups

- Re-run the recall and full lane checks after L1C’s PR #6 merges.
- O must resolve the shared scope-checker ownership-pattern issue.
- The recall test measures **manifest-anchored PDF cells**; it does not independently establish recall for every unanchored table cell.
- Docling fallback and drawing-page classification remain unimplemented.
- Automatic extractor discovery, non-PDF claim emission and pipeline integration remain open.
- The lower-level parser functions do not themselves apply child-process isolation; callers must use the isolated entry points.

## 6. Compliance notes

- Tests and the temporary recall probe used synthetic material. No sample content was read for this work.
- Dependencies were added by O on `main`; L1A did not edit `pyproject.toml`, `uv.lock` or `requirements/`.
- No contract or other protected-path changes were made by L1A.
- V’s independent scope, contract, confidentiality and acceptance review remains outstanding.
