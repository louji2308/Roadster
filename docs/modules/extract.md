# Module: roadster/extract

## Purpose

Local document extraction. Reads text, tables and cells from PDF, XLSX, KMZ and PPTX files, each with its source anchor. Nothing is sent off the machine, and no OCR is performed: values come from text layers only (`roadster/ledger/confidence.py`).

## Main entry points

- `extract_pdf`, `Page`, `Table`, `Cell`, `Word`, `PdfResult` (`pdf.py`): words and tables with bounding boxes, via pdfplumber.
- `extract_workbook`, `WorkbookCell` (`workbook.py`): cells with cached values; formulas are not evaluated and macros are not run.
- `extract_placemarks`, `Placemark` (`kmz.py`): placemark text from KMZ files; external links are not resolved.
- `extract_slide_text` (`slides.py`): slide text with slide references, via python-pptx.
- `extract_pdf_isolated`, `extract_document_isolated`, `recon_document_isolated`, `IsolatedDocument`, `worker_environment` (`isolation.py`): run one document in a time-limited child process.
- `install_socket_guard`, `main` (`worker.py`): child-process entry point.
- `inspect_structure` (`recon.py`): structure-only inspection of one PDF or workbook, in the child.
- `PageReader`, `default_workers` (`pages.py`): reads PDFs page by page into the page store. A child process reports the page count, the pages are cut into balanced chunks, and the chunks of every document run in one bounded pool of child processes (`prefetch`). Stitching of tables across pages is done once, on the assembled document.
- `extract_workbook` (`workbook.py`): one pass per sheet for cached values, merged ranges streamed from the sheet XML (no full workbook load). `file_sha256_many` (`ingest/inventory.py`) hashes files concurrently; the package inventory counts large PDFs in child processes and gives the counts to the page store. A read page is kept decoded (up to `MEMORY_PAGES`) until its document is assembled; store writes and reads run on I/O threads.
- `read_pages`, `count_pages`, `CharIndex`, `table_text`, `page_to_dict` (`pdf.py`): the child's pure read; table cell text is found by a sorted index and binary search, not by scanning every character of the page for every row.
- `PdfClaimExtractor` (`claim_adapter.py`): turns PDF table cells into claims through an injected path resolver.
- `PdfReadCache` (`cache.py`): bounded in-memory cache for PDF reads.

## Inputs

Local PDF, XLSX, KMZ and PPTX files, selected by `roadster/workspace/classify.py` or `roadster/pipeline/extract.py`.

## Outputs

Pages, tables, cells, placemarks and slide text, each with its anchor (page, box, sheet and cell, or slide). Claims are built later in `roadster/ledger`.

## Rules and limits

- A PDF is read in a child process with a time limit (`ROADSTER_PARSE_TIMEOUT`, seconds; default in `isolation.py`) and a socket guard.
- `ROADSTER_EXTRACT_WORKERS` sets how many child processes read pages at once (default: the machine's cores, at most 8). A child imports no pydantic, to keep its start-up small.
- KML inside a KMZ is capped in size (`_MAX_KML_BYTES` in `kmz.py`).
- There is no OCR. A scanned page with no text layer yields no text (`roadster/ledger/confidence.py`).
- Workbook formulas are not evaluated (`openpyxl`, no macros).
- Tests build PDFs, KMZ and PPTX inputs in code (`tests/extract/`, `tests/pipeline/test_structured_formats.py`).
- Borderless tables (D-63): when a PDF page has no ruled table, `_text_grid` reads words that line up in columns, behind the guard in `accept_grid`, `has_columnar_lines` and `_splits_a_word`. The table has `inferred=True`, its claims carry confidence `INFERRED_GRID` (0.6), and the stored page artifact is version 4. A ruled page is never touched.
