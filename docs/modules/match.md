# Module: roadster/match

## Purpose

Normalisation and matching. It maps table header text onto canonical fields, and it matches table rows to ledger assets only when a rule says they describe the same asset. Vocabularies and rules are data, not code.

## Main entry points

- `load_vocabulary`, `CanonicalVocabulary`, `CanonicalField`, `HeaderMatch`, `VocabularyError` (`canonical.py`): loads `canonical_fields.yaml` and validates it.
- `map_headers`, `HeaderMapping` (`headers.py`): maps a header row; unresolved columns come back as unmapped text.
- `load_rules`, `match_entities`, `MatchRule`, `MatchReport`, `EntityRow`, `Assignment`, `UnmatchedRow`, `RuleError` (`entities.py`): loads `entity_rules.yaml`; matches rows to assets.
- `load_patterns`, `pattern`, `Pattern`, `PatternError` (`patterns.py`): loads `registry/patterns.yaml` (cost labels, chainage phrases, structure codes).
- `normalise_header`, `tokens`, `drop_stopwords`, `is_unit_token`, `split_unit` (`normalise.py`).

## Inputs

Header texts and row values from `roadster/extract` and `roadster/ledger`, plus the YAML vocabularies and rules.

## Outputs

Header mappings, matched assignments, and unmatched rows with the reason for each.

## Rules and limits

- Loading validates the data. A non-snake-case field name, an unknown kind, a duplicate synonym or one synonym bound to two fields is a hard error.
- Asking a pattern id that does not exist is a hard error, never a silent miss.
- A row matches an asset only when the rule's text matches and its chainage agrees within that rule's tolerance (Decimal, metres).
- There is no fallback to the nearest asset. An unmatched row is reported with its reason.
- No model is used. Matching is rule-based.
- Synonyms and patterns are changed by editing YAML and adding a test, not by changing an extractor.
