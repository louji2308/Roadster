# Module: roadster/workspace

## Purpose

Storage and processing of one workspace's package: a zip or folder the officer uploads, checked for unsafe content, inventoried, typed, run through the pipeline, and kept as one view. Each workspace keeps its own files and run; nothing from one workspace is read for another.

## Main entry points

- `store_zip`, `store_folder`, `install`, `inventory`, `confirm_file_type`, `read_package_manifest`, `read_package_state`, `apply_confirmed_types`, `package_mode`, `InventoryItem` (`packages.py`).
- `extract_zip`, `copy_folder`, `clean_relative` (`safety.py`): refuses unsafe content.
- `classify`, `document_type` (`classify.py`): status from the path; type guessed from the file name.
- `run_workspace(workspace, project, report)` (`run.py`): runs the pipeline and replaces the workspace run.
- `build_view`, `write_view`, `load_view`, `WorkspaceView`, `run_record` (`view.py`).
- `render_crop` (`crop.py`): evidence crops for an anchor, with a stated reason on failure.
- `WorkspaceError` (`errors.py`): the one error type this package raises.
- `limits_from_env`, `PackageLimits` (`limits.py`).

## Inputs

- An uploaded zip or a local folder.
- The officer's confirmed type for each file (`package-types.json`).
- Environment limits: ROADSTER_MAX_UPLOAD_MB, ROADSTER_MAX_PACKAGE_ENTRIES, ROADSTER_MAX_UNPACKED_MB, ROADSTER_MAX_COMPRESSION_RATIO. Defaults are in `limits.py`.

## Outputs

- `workspace/<id>/package/` (the files), `package-manifest.json`, `package-types.json`.
- `workspace/<id>/run/` with `view.json` (the view the API serves) and the pipeline output.

## Rules and limits

- Refused with a code (`safety.py`): NOT_A_ZIP, ZIP_ENCRYPTED, ZIP_SYMLINK, ZIP_DUPLICATE_ENTRY, ZIP_PATH_TRAVERSAL, PACKAGE_EMPTY, and other size and name checks. The upload size limit is checked in the API (`UPLOAD_TOO_LARGE`).
- Only PDF, XLSX, KMZ and PPTX are read. Other formats are listed as unsupported. Every file appears in the coverage.
- A file's type comes from its name, or from the officer's confirmation. A name that matches nothing is OTHER.
- The package's own `manifest.json` cannot set the mode. The mode is REAL (D-08).
- Staged copies get neutral names, so file names do not reach the pipeline logs.
- Installing a package clears the run, so a result is never shown for files that have since been replaced.
- A run with no readable file fails with NO_READABLE_DOCUMENTS. A pipeline error fails with PIPELINE_ERROR and keeps nothing.
- Each finding and claim ID in the view is scoped to its workspace (a short hash of the project ID).
