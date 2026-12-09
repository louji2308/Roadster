# Module: roadster/ingest

## Purpose

Content-addressed inventory of input files. It records a document's SHA-256 and format without logging any document content. It is the first step of the pipeline.

## Main entry points

- `inspect_document(path, doc_type)` (`inventory.py`): reads the file in chunks and returns a `DocumentInventory`.
- `DocumentInventory` (`inventory.py`): `sha256`, `format`, `doc_type`.
- `SUPPORTED_FORMATS` (`inventory.py`): pdf, xlsx, kmz and pptx. Any other suffix is recorded as `unsupported`.

## Inputs

A file path and its document type. The type is confirmed by the officer at intake and falls back to the filename suggestion in `roadster/workspace/classify.py`.

## Outputs

A `DocumentInventory` for each file. The pipeline writes `ingest.json` from these records (`roadster/pipeline/run.py`).

## Rules and limits

- Only the hash, the format and the type are returned. File names are not written to logs by this module.
- Format is judged from the suffix. Header checks for PDF and the zip signature for KMZ and PPTX are in `roadster/pipeline/folder_ingest.py`.
- The officer's confirmed type is applied to the inventory by `apply_confirmed_types` (`roadster/workspace/packages.py`).
- Files of an unknown type are passed through with type OTHER, and the run notes them (`roadster/pipeline/run.py`).
