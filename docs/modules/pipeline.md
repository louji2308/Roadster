# Module: roadster/pipeline

## Purpose

Glue for one end-to-end run on a staged package: ingest, extract, ledger, engines, Skeptic. Each step writes an artifact and is skipped when its input key and output hash are unchanged.

## Main entry points

- `run_pipeline(package, out, progress)` and `RunResult` (`run.py`): runs the five steps and returns counts, step states and notes.
- `read_manifest`, `project_from`, `ingest`, `extract_package`, `write_ledger`, `load_claims`, `claims_payload`, `unmapped_rows`, `PackageDocument` (`extract.py`).
- `StepCache`, `key_for`, `sha256_file`, `read_json`, `write_json` (`cache.py`).
- `discover_engines`, `run_engines`, `skeptic_source`, `RunContext`, `DiscoveredEngine` (`engines.py`).
- `stage_folder` (`folder_ingest.py`): stages a folder with no manifest into the form the pipeline reads, without changing the folder.

## Inputs

A staged package folder that contains `manifest.json`, and the document files it lists. `roadster/workspace/run.py` builds this from an uploaded package or a local folder.

## Outputs

In the output folder: `ingest.json`, `claims.json`, `ledger.sqlite`, `candidates.json`, `findings.json` (with the counts and the notice), and `extraction.json`.

## Rules and limits

- Steps: ingest, extract, ledger, engines, skeptic. Their states are `ran`, `cached` or `absent`.
- Registry load failure is a note, not a crash. Rule cards and provisions are then not applied, and the note says so.
- The Skeptic receives provenance for each rule. A rule with a rule card takes the card's provenance. A rule with no card takes internal provenance A (PLAN D-20), so it may raise CRITICAL or MAJOR.
- Documents of type OTHER get a note and are not compared.
- If an engine fails, its step is not cached, so the next run tries again.
- Engines and the Skeptic are discovered by scanning the packages. Nothing is listed by hand.
- Stale text: the module docstring of `run.py` says artifacts go to `artifacts/e2e`. The code default is `.private/pipeline-run` (`DEFAULT_OUT`).
- Stale text: the note "roadster.skeptic not on main" in `run.py` refers to an old branch state. The Skeptic is present in the tree.
