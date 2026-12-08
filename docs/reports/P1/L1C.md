Historical record. For current facts see docs/CURRENT-STATE.md.

# P1 / L1C — Synthetic package · worker report

Worker: opencode, tier 2 · branch p1/L1C-synthetic-package · PR #6 · final commit 0eceb73
Status: lane complete — report approved by H; awaiting V's verdict on PR #6

## 1. What the lane had to deliver
MUST: deterministic renderers for Schedules A–D, TCS schedule, report chapters, BOQ and
curve workbooks, KMZ and PPTX; a defect injector covering at least 12 of D01–D20 plus
H01–H07; a manifest recording document/page/cell anchors; a deterministic train/test split;
and the `roadster synth` CLI. SHOULD: metamorphic transforms. COULD: drawing-lite PDFs.

## 2. Delivered
- `roadster/synth/model.py` — seeded truth: 25 structures, station equation 2+000 = design
  2+050, limits 0–12 000 m, BOQ lines, TCS intervals, curves, deviations, facilities.
- `roadster/synth/documents.py` + `pdfdoc.py` + `anchors.py` — PDF renderers with one anchor
  per printed cell (page + PDF-native bbox), SYNTHETIC watermark, ruled page furniture.
- `roadster/synth/render_xlsx.py` / `render_kmz.py` / `render_pptx.py` / `ooxml.py` —
  workbooks, KML placemarks and deck; archive timestamps fixed for determinism.
- `roadster/synth/defects.py` — D01–D20 plus H01–H07; each instance names the anchors a
  detector must compare; evidence is declared as (doc, entity, attribute) and resolved to
  real anchor ids at build time.
- `roadster/synth/manifest.py` + `fixtures/synthetic/manifest.schema.json` — manifest and
  its lane-local schema (1.0.0).
- `roadster/synth/package.py` — builds the package and manifest; `verify.py` re-opens every
  PDF/sheet/KMZ/slide and checks each anchor.
- `roadster/synth/variant.py` — presentation-only transforms: chainage-metres,
  header-synonyms, reorder.
- `roadster/cli.py` — `synth --seed/--out/--metamorphic/--check` (synth subcommand only).
- `fixtures/synthetic/seed-0/` — committed fixture (12 files) used by `--check` and by L1A.
- `tests/synth/` — 37 tests: schema, counts, hashes, anchor ids/locations, read-back, split
  boundaries, defect coverage, hard negatives, determinism across a wall-clock gap, all
  metamorphic transforms, CLI exit codes, no unlisted package files.
- `docs/modules/synth.md`.

## 3. Verification evidence
| Command | Measured result |
|---|---|
| `uv run python -m pytest tests/synth -q` | 37 passed |
| `uv run python -m pytest` | 49 passed, 1 warning |
| `uv run ruff check .` | clean |
| `uv run mypy` | clean, 38 source files |
| `uv run roadster synth --seed 0 --check` | `synth check OK · 11 documents · 329 anchors · 23 defects` |
| two builds of seed 101, 1.1 s apart | manifest equal, all document hashes equal |
| read-back of seed 7 | 329 anchors checked, 0 problems |
| `make verify-lane LANE=L1C` | green: lint, types, 49 tests, contracts, confidentiality, 44 licence records, `scope ok: 37 path(s) within L1C` |
| fresh local clone -> `uv sync` -> `roadster synth --seed 0 --check` | `synth check OK` (committed fixture reproduces byte for byte outside the worktree) |
| seed-0 build | 0.27 s, 12 files, 448,096 bytes (11 documents, 15 pages, 10 sheets, 18 table segments, 19 defect families, 7 hard negatives) |

The seed-0 numbers above are structure-only (counts, hashes, page numbers); no document
text or value is reproduced here. V's independent verdict was still pending when this report
was written; `not run` would apply to any V check not yet recorded.

## 4. Decisions taken inside the lane
1. The manifest is a lane fixture, not a C1–C5 contract; schema version 1.0.0 lives at
   `fixtures/synthetic/manifest.schema.json` and it was pushed in the first slice.
2. Anchor id = `anc-` + first 16 hex of `sha256(doc|entity|attribute|literal|page|cell)`, so
   the same statement at the same place keeps one id across rebuilds.
3. PDF anchors use PDF-native coordinates (origin bottom-left); XLSX/PPTX/KMZ anchors use
   sheet + cell.
4. Determinism: `rl_config.invariant`, fixed Office archive timestamps and fixed
   `docProps/core.xml` dates, and ASCII-only printed literals (typographic punctuation is
   mapped). This was needed because openpyxl stamps `datetime.now()` on save.
5. The defect catalog lives in `roadster/synth/defects.py` because `contracts/defects.yaml`
   does not exist yet.
6. BOQ anchors are occurrence-suffixed (`EW-01#1`, `WMM-01#1/#2`) except SUB-TOTAL and
   CARRIED-FWD, because one line item can appear twice with different seeded values.
7. Read-back crops each page to the anchor bbox and drops the rotated watermark glyphs
   before comparing, so a neighbouring cell cannot leak into the result.
8. Metamorphic variants must keep a multiset equality of every (value, chainage, unit,
   basis) triple; a test asserts this for all three transforms.
9. Dependencies are O-owned (plan re-plan 14:05). The lane briefly carried a dependency diff
   under the ASK default; it was dropped once O added the libraries to `pyproject.toml`, and
   the branch now has no `pyproject.toml`, `uv.lock` or `requirements/` change.

## 5. Gaps, deviations and follow-ups
- D11 (code-limit violation) is catalogued but not injected; 19 of 20 families are covered,
  above the ≥ 12 requirement.
- `contracts/defects.yaml` is absent; if O freezes it later, the catalog should move there.
- `synth --check` compares the parsed manifest and every document hash; it does not compare
  the manifest file's formatting, so a pure whitespace edit to `manifest.json` would not be
  caught by `--check` (the schema test would still pass).
- Drawing output is drawing-lite: ruled tables and notes, no CAD geometry and no scaled
  measurement.
- This report was approved by H on 2026-12-06; V's verdict on PR #6 and O's merge remain
  outside this lane.

## 6. Compliance notes
- No sample access, no sample-derived content, no network at runtime. Every page, sheet,
  slide and the KMZ description carries SYNTHETIC; the CLI prints the split, never content.
- Dependencies are declared by O in `pyproject.toml` and recorded in `LICENSES.csv`; all are
  MIT/BSD/Apache-2.0, local-only, no AGPL/GPL-linking and no PyMuPDF.
- Lane paths only; `make verify-lane` reports `scope ok: 37 path(s) within L1C`. No protected
  path touched.
