# Module: roadster/sample_cli.py

## Purpose

Structure-only sample commands, run by the human on the human's machine (D-16). They print numbers, fixed labels and hashes only. They never print a document name, text, cell, value or finding field.

## Main entry points

- `add_sample_commands(sub)`: registers the commands with the `roadster` parser (`cli.py`).
- `run_sample_command(name)`: runs one command.
- `SAMPLE_COMMANDS`: `sample-recon`, `sample-run`, `sample-summary`, `sample-export`.
- Makefile targets: `sample-recon`, `sample-run`, `sample-summary`, `sample-export`.

## Inputs

- The sample folder under the private folder (`ROADSTER_PRIVATE`, default `~/roadster-private`), in a `sample` folder.

## Outputs

- Counts, fixed labels and hashes printed to the terminal.
- Run output written to `.private/sample-run` inside the repository (`RUN_DIR`).
- Export written to `submission/private-outputs` inside the repository (`EXPORT_DIR`).

## Rules and limits

- Refused with a message when no sample folder exists under the private folder.
- Open: `RUN_DIR` and `EXPORT_DIR` are inside the repository. Plan D-17 places sample-derived outputs outside the repository. This needs a decision (TODO P1-13 keeps the sample CLI only if it reads the private folder only).
- Agents do not run these commands. The owner runs them and returns structure-only summaries (TODO P8-02).
