# Extraction and ingest

The extraction utilities read locally supplied PDF, XLSX, KMZ and PPTX files.
`inspect_document` records the SHA-256 of the bytes and a format inferred from
the extension; it does not infer a contractual document type.

`extract_pdf` returns page-numbered character and word bounding boxes, ruled
table cells and inferred cell spans, plus an extraction `CoverageRecord`.
Pages without a text layer and pages whose extraction fails are unassessed.
An unreadable PDF produces an explicit error rather than an empty success.
`PdfReadCache` holds up to 16 content-addressed results in memory and accepts an
optional independent reader; it does not assert that two reads agree.
`PdfClaimExtractor` accepts an injected document-to-path resolver, checks the
document hash before and after reading, and emits anchored table-cell C1 claims.
These claims make no semantic or compliance determination.
The isolated PDF adapter and the isolated XLSX, KMZ and PPTX entry point run
each parser in a child process with a timeout (`ROADSTER_PARSE_TIMEOUT`, default
120 seconds), stripped proxy variables and a Python socket guard. This is not an
operating-system sandbox; the lower-level parsing functions do not apply it.

Workbook extraction retains sheet/cell references, formulas, available cached
formula values and error flags; formulas are never evaluated. KMZ extraction
reads local KML placemarks only, rejects document type declarations and limits
individual KML members. Slide extraction returns text with slide numbers.
Evidence helpers render PDF crops and workbook neighbourhoods. `tools/recon.py`
prints aggregate structural counts, not document text or file names.

Limits: OCR, drawing classification, the Docling fallback and automatic extractor
discovery are not built. The pipeline runs these extractors on seed 0 and on uploaded
workspace packages; on seed 0 it produces no `workbook_cell` claims (see `undetected-families.md`).
Extraction output is not a finding.
