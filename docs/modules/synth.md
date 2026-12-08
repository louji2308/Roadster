# Synthetic package (L1C)

Purpose: produce a deterministic, clearly synthetic DPR package with a manifest of
document/page/cell anchors and seeded defects, so extractors, engines, the workbench and
the accuracy card can be built and measured without the confidential sample.

## Entry points

| Command | Does |
|---|---|
| `roadster synth --seed N --out DIR` | renders the package and `manifest.json` into `DIR` (default `fixtures/synthetic/seed-N`) |
| `roadster synth --seed N --check` | rebuilds into a temp dir and fails unless the committed fixture reproduces byte for byte |
| `roadster synth --seed N --metamorphic <name>` | presentation-only variant: `chainage-metres`, `header-synonyms`, `reorder` |

Library: `roadster.synth.package.build_package(seed, out, variant, transform)` returns
`PackageResult(root, manifest)`. `roadster.synth.verify.verify_package(root)` re-opens every
file and checks each anchor; it is the "anchors read back" acceptance test.

## Package contents (seed 0)

7 PDFs (Schedules A–D, TCS schedule, DPR report, drawing-lite general arrangement),
2 XLSX (cost workbook, curve workbook), 1 KMZ, 1 PPTX. Measured 2026-12-08 with
`roadster synth --check --seed 0`: 11 documents, 327 anchors, 23 injected defects. The page,
sheet and table-segment counts (15 pages, 10 sheets, 18 segments) and the 279 KiB size are from
the L1C measurement and were not re-measured. The defect catalogue covers 19 families
(D01–D20 with D11 absent) plus 7 hard negatives (H01–H07).

## Manifest

`schema_version` 1.0.0, `mode`/`watermark` `SYNTHETIC`. Records: documents (id, type, path,
revision, sha256, pages/sheets), anchors (id, doc, entity, attribute, literal, decimal value,
unit, chainage, basis, page+bbox or sheet+cell), table segments, defects and counts.
Anchor ids are `anc-` + 16 hex of `sha256(doc|entity|attribute|literal|page|cell)`, so the
same statement at the same place keeps one id. The schema lives at
`fixtures/synthetic/manifest.schema.json`; it is a lane fixture, not a C1–C5 contract.

## Defects and hard negatives

Catalog: `roadster/synth/defects.py` (`contracts/defects.yaml` does not exist yet). Families
D01–D20 cover arithmetic, numerals-vs-words, chainage transposition/limits, station equation,
dimension and span drift, TCS gap/overlap, edition/citation, missing/duplicate structures,
page-number gaps, bid/total/date errors. H01–H07 are look-alikes that must stay silent.
Each instance lists the anchor ids a detector must compare, so a missed defect is a manifest
mismatch, not a guess.

## Seeding

`roadster/synth/plan.py` holds a frozen `DefectPlan` and `plan_for_seed(seed, structures)`.
The plan names, for every family, the entity that carries the defect and the values it uses:
which structure breaches the limits, which chainage is transposed, which structure mixes
existing and design basis, where the width/span drifts, which structure is missing or extra,
the report identity/edition/length/cost, the page gap and empty slide, the marker offset, the
BOQ quantities/rates/item codes, the TCS gap and overlap, and the subtotal delta.

- **Seed 0 is the frozen demo plan.** `CANONICAL` reproduces the committed fixture exactly
  (verified by `roadster synth --seed 0 --check` and `tests/synth/test_determinism.py`).
- **Every other seed** derives one choice per field from
  `sha256("roadster.synth.plan:<seed>:<field>")`, so a plan is deterministic and independent
  of the `random` implementation. Different seeds move the same family to a different
  structure and change the injected numbers; `tests/synth/test_seed_placement.py` asserts ten
  held-out seeds have pairwise-distinct placements.
- **Split.** `model.split_for_seed`: seeds 0–99 train, 100–199 test, everything else
  (including the 2001–2010 evaluation seeds) holdout. Nothing is tuned on holdout seeds.

Hard negatives keep their fixed placements: the trap is the same for every seed. The report
`tests/synth/test_seed_consistency.py` expectations derive from `plan_for_seed`, never from a
hard-coded value.

## Determinism and confidentiality

Two renders of the same seed produce identical manifest and identical bytes, including after
a wall-clock gap: PDFs are built with `rl_config.invariant`, Office archives are normalised
(fixed entry timestamps, fixed `docProps/core.xml` dates), and names/values come only from a
seeded truth model. Every page, sheet, slide and the KMZ description carries `SYNTHETIC`.
No real project name, chainage or value is used. Metamorphic variants change presentation
only; a test asserts every value and every expected verdict is unchanged.

## Limits

Rendering is drawing-lite: tables and ruled cells, no CAD geometry, no scaled measurement.
The manifest schema is lane-local and may change with a version bump before it is promoted.
Defect severity in the manifest is the fixture's expectation; policy severity stays in
`policy/severity.yaml`.
