# Module: roadster/registry

## Purpose

The provision registry: the legal and technical provisions a rule compares against, with their editions and time windows, and the rule cards that bind rules to provisions. Every record carries its provenance and source. The registry proposes nothing on its own; the Skeptic uses it.

## Main entry points

- `load_registry`, `load_provisions`, `load_rule_cards`, `load_bindings`, `registry_problems`, `LoadedRegistry`, `Binding`, `RegistryError` (`loader.py`).
- `resolve`, `Resolution` (`resolver.py`): edition- and time-aware provision resolution.
- `find_citations`, `in_force_on`, `editions_in_force`, `edition_conflicts`, `Citation`, `EditionConflict` (`edition.py`).
- `map_citation`, `BM25Index` (`retrieval.py`): maps free-text citations to registry IDs; the registry decides the match.

## Inputs

- `registry/provisions/*.yaml`, `registry/rulecards/*.yaml`, `roadster/registry/bindings.yaml`.
- `registry/sources.md` holds the sourcing status of each card. It is not read by the code.

## Outputs

`Provision` and `RuleCard` objects for the run; a `Resolution` that names the winning provision or AUTHORITY_CONFLICT with both sources.

## Rules and limits

- Resolution order: candidates for the scope and parameter; discard those not in force, not yet issued, superseded or outside the bid window; a project schedule deviation is taken first; otherwise compare the highest-authority winner with the most recent winner.
- If the two winners disagree on the threshold, the resolver returns AUTHORITY_CONFLICT. It never picks one silently.
- A rule card whose source is not recorded stays provenance C, which means ADVISORY only (PLAN D-07, H-07).
- The TODO records that the shoulder-width provisions have no effective windows, so bid dates resolve to AUTHORITY_CONFLICT (TODO P3-06). This is the honest outcome, not a fix.
- Every rule card needs a binding in `bindings.yaml`. A missing binding is a registry problem.
