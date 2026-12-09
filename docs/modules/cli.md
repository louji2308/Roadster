# Module: roadster/cli.py

## Purpose

The `roadster` command (entry point `roadster.cli:main`). It checks the environment, serves the local API, runs the real pipeline on a folder, and dispatches the sample commands.

## Main entry points

- `main(argv)` and `build_parser()`: command dispatch.
- `_doctor()`: prints the Python, package and contract versions; fails if fastapi, pydantic, yaml or jsonschema cannot be imported, or if the contract files are missing.
- `_serve(host, port)`: runs uvicorn on `roadster.api.app:app`. Defaults are in the parser.
- `_run(args)`: stages a folder as a workspace package and runs the pipeline on it, as the API does.
- Sample commands: dispatched to `roadster/sample_cli.py`.

## Inputs

- `roadster doctor`
- `roadster serve [--host] [--port]`
- `roadster run --package <folder> --project <CODE> --workspace <folder>`

## Outputs

- `doctor`: version lines and OK or FAIL.
- `serve`: the API process.
- `run`: prints the run counts and the workspace path. Errors go to stderr.

## Rules and limits

- `run` exits with code 2 when the package is not a folder or the workspace refuses it (the error code is printed).
- The workspace default is `.private/cli-workspaces` inside the repository. It is git-ignored, but it is still inside the repository tree. Pass a folder outside the repository for real documents.
- `run` prints counts only. Findings are reviewed in the workbench or read from the workspace view.
- Project mode is always REAL.
