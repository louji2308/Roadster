# Module: roadster/privacy.py

## Purpose

The path guard. It refuses any path that could reach sample or private material, before the path is opened. The guard checks paths only. It never opens the file it refuses.

## Main entry points

- `guard_path(path)`: returns the resolved path, or raises `ForbiddenPathError`.
- `private_root()`: the private folder. It is `ROADSTER_PRIVATE` when set, otherwise `~/roadster-private`.
- `ForbiddenPathError`: raised for a refused path.
- `PRIVATE_ENV` = `ROADSTER_PRIVATE`.

## Inputs

A path string or path object.

## Outputs

The resolved path, or `ForbiddenPathError` with a reason that names the file.

## Rules and limits

- Refused: the private folder itself and anything under it.
- Refused: any path with a `Demo` folder in it (case-insensitive).
- In deployed mode, `roadster/api/deploy.py` `refused_reason` adds more refusals, including `.private` folders and the sample and public-data folders.
- Used by the API import route (`POST /api/projects/{id}/import`), by `sample_cli.py` and by `metrics/recall.py`.
- The guard refuses sample and private paths (ROADSTER_PRIVATE and Demo folders).
- Tests: `tests/unit/test_privacy_guard.py`, `tests/api/test_deploy.py`.
