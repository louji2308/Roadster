# Module: make_ui_fixtures

## Purpose

Create deterministic, `SYNTHETIC` UI fixtures that exercise workbench verdict/severity
variants and common claims, evidence, coverage and scoreboard states.

## Inputs and outputs

- Inputs: `contracts/fixtures/findings.synthetic.json` as the finding seed and Pydantic
  contract models in `contracts/models.py`.
- Outputs: `ui/src/fixtures/*.json` and the generated `ui/src/fixtures/index.ts`.
- `build_fixtures()` constructs model-validated payloads. The generator wraps each payload
  with explicit `SYNTHETIC` mode metadata.

## Validation

`python tools/make_ui_fixtures.py --check` compares expected generated content with the
fixture directory and exits nonzero for changed, missing or extra JSON fixtures or a stale
index. Run `python tools/make_ui_fixtures.py` to remove orphaned JSON fixtures and regenerate
the current set. `tests/ui_fixtures/test_make_ui_fixtures.py` checks model validation,
finding-to-claim links and anchors, verdict/severity coverage, and stale-file recovery.

## Limits

The generator uses only synthetic contract data; it is not a production data source or a UI
rendering test. PDF crop responses are images and are not represented by these JSON fixtures.
