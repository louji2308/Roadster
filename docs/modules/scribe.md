# Module: roadster/scribe

## Purpose

Descriptive finding text. The wording is filled from a locked payload by a template, and every number and rule-ID token in the result must come from that payload. No model writes the text.

## Main entry points

- `render(verdict, payload)` (`render.py`): fills the template for a verdict from the payload.
- `verify(text, payload)` (`render.py`): returns the tokens in the text that the payload does not contain. An empty list means the text passes.
- `value_tokens`, `payload_tokens` (`render.py`): tokens the check compares.
- `load_templates` (`render.py`, cached): reads the templates.
- `ScribeError`, `ScribeRejected` (`render.py`).
- `check_wording` (`roadster/skeptic/scribe_check.py`): the check the Skeptic applies. `offending_tokens` lists the tokens that fail.

## Inputs

- A `Verdict` and a payload mapping (subject, document IDs, values, provision, threshold).
- The templates in `registry/templates/findings.yaml`.

## Outputs

A string for `observation_text` on each finding. When the check fails, the Skeptic replaces the text with a fixed sentence that points to the evidence pair.

## Rules and limits

- A number or a rule-ID-like token in the text that is not in the payload fails the check.
- A failing text is never shown as it is. The Skeptic shows the fixed fallback instead (`_verified_wording` in `roadster/skeptic/engine.py`).
- Templates are data. A new wording is a YAML edit and a test.
- The payload uses "not determined" when no provision applies, so the text never implies a governing source that does not exist.
