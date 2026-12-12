# Roadster — upgraded architecture (target design)

Status: **TARGET DESIGN** · 12 Dec 2026 · recovered from the owner's note of the same date.

This file is not a description of the code. `docs/ARCHITECTURE.md` stays the record of what exists
until an item here is implemented and verified; do not copy lines from this file into that file
before then. Items are tracked in `TODO.md` under **P9**; the decisions this file proposes are
recorded in `PLAN.md` §3 as **D-46 … D-55**.

Prototype; confers no right or preference in any NHAI procurement. Every finding and export that
Roadster produces stays marked MACHINE-GENERATED — FOR OFFICER REVIEW.

## 0. How to read this file

Every component carries a status tag:

- `[BUILT]` — described in `docs/ARCHITECTURE.md` as existing.
- `[PARTIAL]` — exists in part; the gap is stated.
- `[NEW]` — proposed here, nothing exists.
- `[PROMISED]` — named in `docs/IDEA.md` but not in the as-built file (the ML package was removed in
  commit 21c195d; no OCR, Docling or vision step is listed as built).

Tool names (Tesseract, PaddleOCR, LibreOffice, ezdxf and so on) are candidates. Licence, size,
language support and accuracy must be checked before one is chosen.

All timings in this file are illustrative arithmetic, not measurements. Benchmark on the sample
before quoting any of them.

Unchanged rules: the product runs on the officer's machine, nothing is sent out, no model supplies
numbers, clause text or severity, and the confidential sample is a frozen test set, never used for
tuning.

## 1. Why the architecture must change

The as-built pipeline (ingest > extract > ledger > engines > skeptic > findings) is correct in shape.
Its extraction step is the weak point, because a real DPR is not a set of clean born-digital PDFs and
Excel files. A real package contains:

- scanned pages, hybrid scans and PDFs with broken fonts;
- Word, old Excel, CSV and CAD files;
- tables that run across pages, borderless tables and merged cells;
- drawings whose meaning is in title blocks, callouts and dimension text;
- photographs, charts and maps;
- several revisions of the same document;
- cross-references ("see Table 5.3", "Drawing No. X") that must resolve.

Two structural limits also hold back efficiency:

- The cache works per step, so one changed file reruns the whole extract step. The unit of work must
  be (file hash, page).
- Every page gets the same treatment. Cheap triage must decide which pages need expensive extraction.

The upgrade adds four things: a page map and router, extractors by page class, a link layer
(cross-references, entity resolution, revision lineage), and a coverage certificate that reports every
page and file that was not understood.

## 2. Design principles

Carried forward:

- Local only. No hosted OCR, LLM, vector or GPU service.
- Every value is copied from a source token and keeps its anchor (document, page, bounding box or
  sheet and cell).
- Engines emit candidates only. The skeptic sets verdict and severity from `policy/severity.yaml`.
- A Critical finding needs provenance A or B, two independent reads that agree, and survival of every
  applicable refutation test.
- Retrieval proposes; the registry disposes.

Added:

- **Never silent.** Anything not read (unsupported format, unreadable page, chart, photo, image-only
  equation) appears in the coverage certificate with a reason. A missing check is a visible gap, never
  a pass.
- **Cheap first.** Triage every page cheaply; extract expensively only where an engine needs it.
- **Untrusted input.** Package contents, filenames, archive structure and `manifest.json` are
  untrusted. Document type and revision come from content, with the officer as final authority.
- **A bad read is not a finding.** Low-confidence extraction produces INCONCLUSIVE or an "unassessed"
  entry, not a CONFLICT.
- **Idempotent and resumable.** Re-running on the same bytes gives the same output. A crash resumes at
  the page.

## 3. System overview

```
Officer's browser
  React workbench (ui/)
    FastAPI app on 127.0.0.1                         [BUILT]
      Store (JSON files)                             [BUILT]
      Workspace + page store (content-addressed)     [NEW]
        Pipeline (DAG, page-level)                   [PARTIAL]
          S0 Intake            safe unpack, inventory, hash, dedupe
          S1 Normalise         DOCX/XLS/CSV > PDF/XLSX, images > PDF, DXF > geometry
          S2 Page map          class + features + fingerprint for EVERY page
          S3 Router            engine needs > pages > extractor chain > priority
          S4 Extract (parallel, per page, cached)
               text | tables | drawings | OCR | spreadsheets | geo | photo catalogue
          S5 Value normalisation   units, locale, chainage, spans, headers
          S6 Ledger + indexes
          S7 Link layer            xref graph, entity resolution, revision lineage
          S8 Engines               candidates only
          S9 Skeptic               verdict, confidence, severity
          S10 Findings, coverage certificate, exports
      Exports (PDF letter, XLSX workbook)            [BUILT]
Registry (registry/)   Policy (policy/severity.yaml)   Contracts (contracts/)
Worker pool (child processes, no network)            [PARTIAL: one child process exists]
```

Data flow rule: workers never write to the ledger. A worker writes its page artifact (JSON, optional
crop images) to the page store and exits. A single ingester process loads artifacts into
`ledger.sqlite`. This keeps SQLite to one writer, avoids lock contention, and lets a crashed worker
lose one page only.

## 4. Pipeline stages in detail

### S0. Intake and safe unpack [PARTIAL]

Today: upload or local-folder import, SHA-256 inventory. ZIP handling is not described.

Add:

- Archive limits: maximum total uncompressed size, maximum entry count, maximum nesting depth, maximum
  compression ratio. Exceeding any limit stops that archive and records it in the certificate.
- Path safety: reject entries whose normalised path leaves the staging folder; do not follow symlinks;
  normalise filename encodings.
- Encrypted archives and files: flag, never guess passwords. Offer the officer a password field later
  (roadmap).
- Nested ZIPs: unpack to the depth limit, keep the parent path as part of the file's identity.
- Folder paths are a signal. `Vol-II/Technical Schedules/` helps classify a file. The path is stored
  with every file.
- Dedupe by hash. The same bytes under two names are processed once and listed twice.
- Sniff by content, not extension. Read magic bytes; a `.pdf` that is a ZIP, or an `.xls` that is HTML,
  is classified by what it is.
- Macros and scripts: never executed. Macro-enabled files are converted with macros disabled; PDF
  JavaScript and embedded files are listed and ignored.

Output: `ingest.json` with, per file: path, size, SHA-256, sniffed format, status (readable,
convertible, unsupported, encrypted, corrupt, skipped_limit), parent archive.

### S1. Format normalisation [NEW]

Goal: reduce the number of formats that downstream extractors must understand.

| Input | Action | Output |
|---|---|---|
| PDF | none | PDF |
| XLSX / XLSM | none (macros ignored) | XLSX |
| XLS, ODS | convert (LibreOffice headless) | XLSX |
| DOCX, DOC, ODT, RTF | convert (LibreOffice headless) | PDF, with DOCX tables also read directly (python-docx) because DOCX tables are structurally exact |
| CSV / TSV | sniff delimiter and encoding | in-memory sheet |
| PPTX | slide text (built) plus slide images | text + page images |
| JPG / PNG / TIFF (multi-page) | wrap each frame as a page | page images, class SCANNED or PHOTO |
| DXF | ezdxf: layers, text entities, dimensions, polylines, blocks | drawing items (see S4-D) |
| DWG | needs a separate converter whose licence must be checked | roadmap; until then listed as `unsupported_format` |
| KMZ / KML / GeoJSON / SHP | read geometry | geo features (see S4-G) |
| Anything else | not read | certificate: `unsupported_format` |

Conversion runs in a sandbox with no network, a hard timeout, and a throwaway profile directory. The
converted file keeps a pointer to its original; findings cite the original file and, where conversion
changes pagination, state that the page number refers to the converted rendering.

### S2. Page map [NEW]

One record for every page of every PDF-like file, computed with a fast renderer and text-layer read.
Target cost is a fraction of a second per page (to be measured).

Record (illustrative schema):

```json
{
  "file_sha": "…", "page_index": 51, "printed_page": "45",
  "class": "DIGITAL_TEXT | SCANNED | HYBRID_OCR | VECTOR_DRAWING | RASTER_DRAWING | BROKEN_FONT | PHOTO | BLANK | ENCRYPTED | CORRUPT",
  "flags": ["rotated_90", "two_column", "small_font", "has_ruled_table", "has_borderless_table_hint", "watermark_suspected", "bilingual"],
  "page_size_pt": [2384, 1684],
  "text": {"chars": 3120, "words": 540, "min_font_pt": 5.5, "median_font_pt": 9.0, "garbled_ratio": 0.0, "script_mix": {"latin": 0.97, "devanagari": 0.03}},
  "image": {"area_ratio": 0.02, "dpi_effective": null},
  "lines": {"horizontal": 38, "vertical": 12},
  "keywords": ["schedule b", "minor bridges"],
  "heading": "Schedule B – Description of the Project Highway",
  "fingerprint": {"text_simhash": "…", "image_phash": "…"},
  "cost_estimate": "light | medium | heavy"
}
```

Classification rules (thresholds are parameters, tuned on public documents and synthetic pages, not on
the confidential sample):

- DIGITAL_TEXT: enough characters from a valid text layer, low garbled ratio, low image area.
- SCANNED: almost no text characters, one or more page-sized images.
- HYBRID_OCR: page-sized image plus a text layer whose glyphs are invisible or whose font is a typical
  OCR font. Treated as SCANNED for anything that feeds a Critical or Major finding, because the hidden
  layer may be wrong. The hidden layer is kept as the first of the two reads.
- VECTOR_DRAWING: many vector paths and short text items spread over a large page, few text lines.
- RASTER_DRAWING: a large image with line-art character and little text.
- BROKEN_FONT: text present but a high share of `(cid:…)`, private-use or replacement characters.
  Routed to OCR.
- PHOTO: dominant photographic image, little text.
- BLANK / separator: no content; recorded so a sheet gap can be told from an empty page.
- ENCRYPTED / CORRUPT: certificate entry; no further work.

The page map also builds the section tree (PDF outline where present, otherwise detected headings), the
printed-versus-physical page number mapping, and the list of repeating header and footer lines (lines
that recur across many pages at the same position, stripped before text extraction and kept as
metadata, since footers often carry the revision).

### S3. Router [NEW]

Each engine declares what it needs, for example `{entity: "minor_bridge", attributes:
["span_arrangement", "chainage"], doc_types: ["technical_schedule", "design_report", "drawing"]}`. The
router:

- Uses the page map's keywords, headings and section tree (and, for free-text routing, the BM25 index
  in section 9) to select candidate pages.
- Assigns each selected page an extractor chain from its class (table below).
- Assigns a priority. Pages feeding values that could reach Critical or Major are processed first and
  get the second read; others follow.
- Puts jobs on a priority queue for the worker pool.

Pages the router does not select are not skipped silently. They are marked `not_requested` in the
certificate, so the officer can see what was never opened.

Routing table:

| Page class | Extractor chain (first read > second read) |
|---|---|
| DIGITAL_TEXT | text layer (pdfplumber) > re-extract with a second parser only if the value feeds Critical/Major |
| DIGITAL_TEXT with ruled table | lattice table extraction > Docling or stream-mode fallback where cells disagree |
| DIGITAL_TEXT with borderless table | stream/whitespace table extraction using word boxes > second extractor |
| SCANNED, HYBRID_OCR | deskew, render 300–400 DPI > OCR per cell or per line > second OCR engine or vision read |
| BROKEN_FONT | render > OCR (text layer is discarded for those glyphs) |
| VECTOR_DRAWING | text items with positions > drawing parser (S4-D) |
| RASTER_DRAWING | render > OCR on regions > optional local vision model |
| PHOTO | catalogue only (S4-P) |
| Spreadsheet sheet | openpyxl, read-only streaming; formulas and cached values both (S4-X) |

### S4. Extraction

All extractors run in child processes with a per-page timeout, a memory limit, and no network. Each
returns a page artifact, never writes to the ledger, and is cached under the key
`(file_sha, page_index, extractor_name, extractor_version, params_hash)`.

#### S4-T. Text [PARTIAL]

- Reading order: recursive XY-cut over word boxes, so two-column pages and sidebars come out in the
  right order.
- Word merging: character gap tolerance is relative to font size, not absolute, because small fonts
  glue words together.
- Super- and subscripts (m², footnote asterisks such as 47.3*) are kept as flagged tokens, not merged
  into the number.
- Double-drawn "bold" text (every glyph printed twice) is de-duplicated.
- Watermark text (same string, large size, rotated or low contrast, repeated on pages) is tagged and
  removed from the value stream.
- Headers and footers recorded in S2 are stripped from body text and kept as metadata.
- Every token keeps (page, bbox, font size, rotation).

#### S4-B. Tables [PARTIAL]

Stored as a sparse cell list: `(table_id, row, col, rowspan, colspan, text, bbox, is_header)`, never a
dense 2D array. Merged cells are first-class.

Steps:

- Detect ruled tables from line geometry; detect borderless tables from aligned word boxes (consistent
  column x-positions across rows).
- Build the cell grid; resolve merged cells from line gaps.
- Multi-page stitching: table B continues table A when it begins at the top of the next page, has the
  same column count and column x-positions within tolerance, and either repeats the header row or has
  none. Stitched tables keep every original page anchor, so a cell still cites its own page.
- Header detection across multi-row headers (a header can span 2–3 rows with merged parents).
- Header normaliser maps header text to canonical fields. Cheap path: exact and fuzzy synonym match
  against `registry/patterns.yaml`. Trained path: the character n-gram linear classifier from
  `docs/IDEA.md` §6.6 `[PROMISED]`; if it stays out of scope, the synonym path alone is used and its
  accuracy and abstention rate are reported.
- Empty states: explicit NIL, missing, unreadable, document-not-supplied.
- Subtotal and carried-forward rows are flagged so the BOQ duplicate check and the subtotal refutation
  test can use them.
- Column typing from the header (length, count, amount, chainage) so OCR and parsing can apply field
  constraints.

#### S4-D. Drawings and their elements [NEW]

Scope is stated honestly: text-layer and OCR-based reading of drawing annotations. No geometric
understanding of a drawing beyond what the file explicitly carries.

| Element | Method | What goes in the ledger |
|---|---|---|
| Title block | Locate the bottom-right or right-hand block by layout (a rectangle containing labelled fields); read fields: drawing number, title, revision, date, scale, chainage range, sheet "n of N" | document identity, revision, chainage range |
| Revision table | The table of revisions (rev, date, description) next to the title block | revision history |
| Notes and general notes | Text blocks in a notes region | claims of type `drawing_note` |
| Callouts and leaders | Cluster nearby text boxes with an R-tree; link a leader line's end to its text | structure type, dimensions, material |
| Dimension text | Numeric tokens with units near dimension lines | `drawing_dimension` claims; written dimension wins over scaled (the model contract clause; the scaled-dimension row was removed, PLAN D-30) |
| Legends and symbol keys | Region with symbol-plus-text pairs | label dictionary for the drawing |
| Cross-section tables and quantity tables on drawings | Treated as tables (S4-B) | claims as for any table |
| Chainage ticks and station labels | Pattern match in text items | chainage anchors on the drawing |
| Scale bar and north arrow | Detected; used only for the "scale" field | scale string |
| Raster drawings | Render, OCR regions, optional local vision model | accepted only if the value also appears in OCR text |

Vision rule: a local vision model may suggest where a callout is or what it says. A value enters the
ledger only if the same characters are corroborated by the OCR read on that region. Otherwise the item
is INCONCLUSIVE and listed for the officer.

Large sheets (A0): render in tiles (for example 2000 × 2000 pixels with overlap) so memory stays
bounded; text from tile overlaps is de-duplicated by bounding box.

DXF files: ezdxf gives text, dimension entities, layers and block attributes directly, which is more
reliable than rendering. Layer names are a classification signal.

#### S4-O. OCR [NEW]

- Render at 300–400 DPI (higher for pages whose median font is small).
- Deskew and de-rotate (use the page's rotation flag, then detect residual skew).
- Per cell for tables, per line for prose. Whole-page OCR on a table loses structure.
- Engine candidates: Tesseract or PaddleOCR (both run locally; verify language data for English and
  Hindi, and the licence of any model files shipped in the image).
- Every OCR token carries a confidence.
- Confusable control: 6/9, 0/8, 1/7, dropped decimal point, lost minus sign. Numeric columns are
  re-read with a digit-only configuration, and the result is compared to the first read.
- Two reads agree for any value feeding Critical or Major: either two OCR engines, OCR plus the hybrid
  page's hidden text layer, or OCR plus the vision read. Disagreement gives INCONCLUSIVE.
- Low-confidence values are never silently dropped; they are stored with their confidence and appear
  in the certificate as "read with low confidence".

#### S4-X. Spreadsheets [PARTIAL]

- Open with `read_only=True` streaming for large BOQs (tens of thousands of rows); no full load into
  memory.
- Read each workbook twice: formulas (`data_only=False`) and cached values (`data_only=True`), then
  compare.
- Detect and report: hidden sheets, hidden rows and columns, merged ranges, numbers stored as text,
  external links, array formulas, error values, volatile functions, protected sheets.
- Calculation findings: a hard-coded number where neighbouring rows use a formula; a cached value that
  differs from recomputation; a total that does not equal its range.
- Every cell keeps `(sheet, cell, formula, cached value, number format)`.

#### S4-G. Geospatial [PARTIAL]

Today: KMZ placemarks only.

- Read KML lines and polygons, GeoJSON, and shapefiles. Handle coordinate reference systems with
  `pyproj`; store WGS84 plus the source CRS.
- Build the alignment as a polyline with cumulative distance. Compare alignment length with the project
  chainage span (existing and design basis separately).
- Linear referencing: project each structure point onto the alignment (nearest point on segment, found
  with an STRtree) to obtain a geometric chainage, and compare with the chainage in the schedule. A
  tolerance and the reason for any difference are stated; geometric chainage is evidence, not a
  verdict.
- Photo GPS (S4-P) is checked the same way.

#### S4-P. Photographs and media [NEW]

Catalogue only: file, page, thumbnail, EXIF date and GPS, caption text if present.

GPS and date are linked to the chainage spine as supporting evidence for a structure ("photo geotagged
40 m from the stated chainage").

No visual defect detection. Marked "not assessed" in the certificate.

#### S4-C. Charts and graphs [NEW, minimal]

- Detect by page class (large vector or raster region with axis text).
- Do not read values off the plot. Where the underlying table or Excel sheet exists, use that (it is
  the primary source).
- Marked "chart not assessed" in the certificate otherwise.

#### S4-E. Equations and calculations [PARTIAL]

- Spreadsheet formulas are read directly (S4-X).
- Where a document shows a calculation as a table of inputs and outputs, the engine recomputes the
  output from the inputs with `Decimal` (round-half-up at two places per Clause 1.3, stage declared in
  the evidence).
- Rule-card formulas (for example R = V² / (127(e + f))) run on extracted inputs.
- A unit layer (a unit library such as `pint`, or a small own table) converts and checks units: m, km,
  mm, m², m³, MT, kg, %, and compound forms. A unit mismatch (value in km compared with metres, "Cum"
  versus "Sqm") is its own finding type; it never silently converts across dimensions.
- Equations that exist only as images, or as typeset formulas without a text layer, are not parsed. The
  certificate says so, and the input tables are recomputed instead.

### S5. Value normalisation [PARTIAL]

- Chainage spine `[BUILT]`: all formats to metres (12+480, 12.480, Km 12/480, ranges, "Km 12+480 to
  Km 14+200"), basis existing or design, existing-to-design map from Schedule A Annex-I.
- Locale layer `[NEW]`: Indian digit grouping (1,00,000), lakh and crore words, decimal comma risks,
  Devanagari digits (० to ९) mapped to ASCII with the original text preserved, bilingual headers.
- Span-arrangement grammar `[BUILT per docs/IDEA.md; verify]`: "N x L", "N span(s) of L m", "1 span
  with 12 m span length", trailing asterisks.
- Numerals versus words `[BUILT per docs/IDEA.md; verify]`: amounts and quantities written both ways.
- Document-type suggester `[NEW]`: from title-page text, headings and table headers, with a small
  linear model or keyword scoring. The result is a suggestion shown to the officer (existing
  confirm-type action), never trusted over the officer.

### S6. Ledger and indexes [PARTIAL]

The existing twelve-table ledger remains the core. Proposed additions (names illustrative, schema to be
fixed in design):

| Table | Purpose |
|---|---|
| files | one row per file: sha, path, sniffed format, status, parent archive, original or converted |
| pages | the page map record above, one row per page |
| tables, cells | sparse cell model with merged-cell spans and stitch group id |
| drawing_items | title-block fields, notes, callouts, dimensions, with bbox |
| xrefs | reference text, source claim or page, target type and target id, resolution status |
| geo_features | geometry, CRS, linked chainage |
| page_lineage | page identity across revisions: unchanged, changed, new, removed |
| coverage | per rule, per page or file: eligible, checked, unassessed, reason |

Indexes:

- `(entity_type, attribute, chainage_m)` on claims, so comparison is a range scan.
- `(file_sha, page_index)` on every page-keyed table.
- An in-memory interval structure on chainage ranges (section 9).

SQLite with WAL stays adequate on one machine. Single writer (the ingester), many readers (the API).

## 5. The link layer (S7) [NEW]

### 5.1 Cross-reference graph

- Reference phrases are found with one compiled pattern set (or Aho-Corasick) per page: "Table 5.3",
  "Annexure 4", "Drawing No. …", "Schedule B", "Clause 12.4", "Chapter 6", "IRC:SP:73-2018".
- Targets are resolved to ledger objects: tables by caption number, drawings by title-block drawing
  number, chapters by the section tree, codes by registry id.
- The graph is directed: source claim or page → target object.
- Dangling reference (target not in package) becomes a completeness finding, subject to the same
  skeptic and the officer-set severity policy. A reference to a document the package says it does not
  supply is a different state from a reference that simply does not resolve.
- Wrong-target reference (the cited table exists but holds a different subject) is an Advisory
  candidate only; it needs the officer.
- Code citations resolve to registry entries; documents citing different editions of the same code are
  flagged (existing rule).

### 5.2 Entity resolution

Structures appear as "Minor Bridge at Km 12+480", "MNB-07", "Bridge No. 7", "culvert at 12.48 km". The
same physical structure is therefore a cluster of mentions.

- Blocking by structure type (with a synonym table) and chainage bucket. The bucket width is a tuned
  parameter; compare within the bucket and the neighbouring buckets so edge cases are not lost.
- Scoring with the Fellegi–Sunter matcher from `docs/IDEA.md` §6.6 `[PROMISED]` over type, chainage
  proximity, identifier agreement. Abstain below a margin: unmerged mentions stay separate rather than
  producing a false match.
- Union-find merges accepted pairs into entity ids with near-constant-time operations.
- An entity keeps all its claims; a disagreement inside an entity is a candidate CONFLICT.

### 5.3 Revision and version lineage

Revision sources, in order of trust:

1. Officer-confirmed value.
2. Title block or cover-page revision field.
3. Footer or header text ("Rev 2", "R1", "Draft", date).
4. Filename token.
5. File metadata (PDF Info and XMP dates and producer; DOCX and XLSX core properties). Metadata is a
   hint only; modification dates change on copy.
6. `manifest.json`. Untrusted (D-08). It may be displayed as "package says", never used as the
   governing value. Closing D-08 means changing `_declared_documents` in
   `roadster/workspace/packages.py` so it can no longer set document type, document id or revision.

Consequences:

- The skeptic's revision test compares claims only when both revisions are known from trusted sources;
  unknown revision on either side downgrades a CONFLICT to INCONCLUSIVE with a reason.
- Where two revisions of one document are present, a conflict between them is reported as a revision
  change, not an inconsistency, unless the older revision is cited by another document.

Page lineage across resubmissions: each page has a text SimHash and, for drawings, an image perceptual
hash. Pages are matched between packages by identity (title-block drawing number, section path, table
caption) first, then by near-duplicate hash through locality-sensitive buckets. Each page becomes
unchanged | changed | new | removed.

- Unchanged pages reuse cached extraction and prior findings.
- Changed and new pages are re-extracted.
- The closure tracker (existing roadmap item) uses this lineage to mark each earlier observation
  closed, open or new.

## 6. Engines, skeptic and findings (S8–S10)

Engines `[BUILT]`: unchanged interface (candidates only), now fed by the ledger with page-level
provenance.

Comparison strategy `[NEW]`: engines do not compare all pairs of claims. They group claims by (entity or
candidate key, attribute, basis) and compare inside each group, with the interval structure for range
checks (project limits, overlaps, gaps). Expected cost is roughly linear in the number of claims plus
the number of true candidates, instead of quadratic.

New defect families (each needs a rule id in `policy/severity.yaml`, seeded tests and hard negatives):

- dangling and wrong-target cross-references;
- revision mismatch between documents that should agree;
- unit mismatch;
- formula versus cached-value mismatch; hard-coded cell in a formula column;
- hidden sheet, row or column that carries quantities;
- chainage outside the alignment length or far from the geometric chainage;
- drawing title-block chainage range that does not cover its structures;
- drawing sheet "n of N" gap;
- photo geotag far from stated chainage (Advisory).

Skeptic `[BUILT, extended]`: the seven refutation tests stay. Added: an extraction-quality test (was the
value read at low confidence, from a hybrid or broken-font page, or from a stitched table?), which can
downgrade a finding to INCONCLUSIVE, and a conversion test (did format conversion change layout where
the finding depends on it?).

Severity `[BUILT]`: still from the policy file. Extraction confidence changes confidence, never
severity. A Critical finding needs two agreeing reads; a single OCR read can never be enough.

Coverage certificate `[PARTIAL]`: extended to show, per file and per page class, how many pages were
processed, read with low confidence, not requested, unreadable, or out of scope (charts, photos,
image-only equations, DWG). Per rule, as before: eligible, checked, unassessed, reviewed.

## 7. Coverage of the 16 DPR topics

| # | Topic | Handling in the upgraded design | Not covered (stated in certificate) |
|---|---|---|---|
| 1 | Package formats (ZIP, folders, loose files) | S0: safe unpack with limits, path guards, nested archives, hash dedupe, folder path as a signal | Encrypted archives without a password; archives over limits |
| 2 | File formats | S1: PDF, XLSX native; XLS, DOCX, DOC, ODS, CSV, images converted; DXF via ezdxf; geo formats read | DWG until a converter is chosen; unknown binary formats |
| 3 | Types of engineering documents | Content-based type suggester plus officer confirmation; folder path and title block as signals | Documents whose type cannot be inferred stay "unclassified" and unchecked |
| 4 | Text content | Reading-order fix, header/footer stripping, section tree, printed-versus-physical page numbers | Text inside images without OCR success |
| 5 | Tables | Lattice and borderless extraction, multi-page stitching, sparse cell model, header normaliser, NIL states | Tables that no extractor reads consistently go to INCONCLUSIVE |
| 6 | Engineering drawings | Title block, revision table, notes, callouts, dimensions, legends, drawing-embedded tables | Geometric understanding of the drawing |
| 7 | Elements inside drawings | As the S4-D table; DXF layers and entities where DXF is supplied | Symbol meaning without a legend; hand-drawn marks |
| 8 | Scanned documents | Page class SCANNED/HYBRID, OCR per cell, confusable control, two agreeing reads for Critical/Major | Very poor scans: reported unreadable |
| 9 | Charts and graphs | Use the underlying table or Excel | Values read from the plot are not extracted |
| 10 | Maps and geospatial | KML/KMZ/GeoJSON/SHP alignment, linear referencing, length and chainage checks | Satellite imagery interpretation |
| 11 | Photographs and media | Catalogue, EXIF GPS and date as supporting evidence | Visual content of the photograph |
| 12 | Different types of PDFs | S2 page classification and routing per class | Corrupt or encrypted PDFs |
| 13 | Equations and calculations | Excel formulas, recomputation with Decimal, unit layer, rule-card formulas | Image-only equations |
| 14 | Data inconsistencies | Blocked comparison within groups, existing families plus the new families in section 6 | Inconsistencies in content that was never read |
| 15 | Revisions and versions | Trusted revision sources, manifest demoted, page lineage, closure tracker | Revision cannot be determined: INCONCLUSIVE |
| 16 | Metadata and cross-references | Metadata as hints, cross-reference graph, dangling-reference findings, code-citation resolution | References to documents outside the package |

## 8. Small fonts and poor quality, and how each is handled

| Problem | Where it shows | Mitigation |
|---|---|---|
| Very small digital text | Words glue together, characters touch | Word-merge tolerance relative to font size; text layer is unaffected by size; check `min_font_pt` in the page map |
| Super- and subscripts, footnote marks | `47.3*`, `m²` read as `m2` | Flag scripts by baseline offset and size ratio; keep the mark as a separate token |
| Broken font encoding | `(cid:123)` or private-use characters | Garbled ratio per page; over the threshold, discard the text layer and OCR |
| Fake bold (double-drawn) | Repeated characters | De-duplicate glyphs with the same position and char |
| Small text in scans | Digits confused | 300–400 DPI render, higher where median font is small; per-cell OCR; digit-only re-read for numeric columns |
| Skew, rotation, speckle | OCR drops characters | Rotation flag first, then deskew; light denoise only; keep the original image as evidence |
| Low contrast, stamps over text | Stamp text mixes with values | Colour-aware separation where available; low-confidence marking; two reads |
| Watermarks | Interleaved text | Repeated large rotated strings tagged and removed from the value stream |
| Hybrid scan with wrong hidden text | Hidden layer disagrees with the image | Treat as scanned; hidden layer is one read, OCR the other; disagreement is INCONCLUSIVE |
| A0 drawings | Memory exhaustion | Tiled rendering with overlap, per-page memory limit, worker recycling |
| Bilingual pages | Hindi and English mixed | Script mix recorded in the page map; OCR language set chosen per page |
| Dropped decimal or minus | Value off by a factor of ten | Confusable flag; plausibility check against column type and neighbouring rows; two reads |

## 9. Large packages: getting information quickly

### 9.1 Principle

Make `(file hash, page)` the unit of work, run two passes, and cache by content.

- Pass 1, page map (every page, cheap). No table extraction, no OCR. Produces the S2 record.
- Pass 2, targeted extraction (only routed pages). Heavy work happens only where an engine's declared
  needs map to a page.

### 9.2 Execution model

- Job graph: each job is `(file_sha, page_index, extractor, version, params)`. The cache key is exactly
  this tuple. A hit costs a file read.
- Worker pool: a fixed number of child processes (default: logical cores minus one, with a memory cap
  per worker). Page batches go to workers; each job has a timeout; a timeout or crash marks that page
  failed and continues.
- Recycle workers after a set number of pages or a memory threshold, to release renderer memory.
- Priority queue: values that may feed Critical or Major (second reads, OCR on those pages) come first,
  so an early partial result is useful while the rest runs.
- Progress and partial results: the job record reports pages done, failed and pending, so the UI shows
  findings from finished pages before the run completes.
- Resubmission: page lineage (5.3) means only changed or new pages are extracted.

### 9.3 Illustrative arithmetic (not a measurement)

If the page map takes about 1 s per page, a 5,000-page package is about 83 minutes on one core and
about 12 minutes on eight. If the page map is faster than 1 s, these shrink. If 15% of pages need heavy
extraction at 5–10 s each, that is 750 pages × 5–10 s, about 1–2 hours of core time, or roughly 8–16
minutes on eight cores. Benchmark the page map and each extractor on a representative set, then publish
measured medians and 95th percentiles in the performance section of the technical documentation.

### 9.4 Data structures and algorithms

| Structure or algorithm | Used for | Why |
|---|---|---|
| Hash map keyed (entity type, attribute) with chainage buckets | Blocking in comparison and entity resolution | Compare only claims that can matter; avoids quadratic all-pairs |
| Sorted array or interval tree on chainage (metres) | Range queries, project-limit checks, gaps and overlaps | Logarithmic search, linear sweep for gaps |
| Union-find | Merge mentions into entities | Near-constant-time merges |
| R-tree or grid hash on bounding boxes | Group drawing text into callouts; link text to table cells | Spatial neighbour queries without scanning all items |
| STRtree on alignment segments | Chainage from coordinates | Fast nearest-segment lookup |
| Recursive XY-cut | Reading order | Handles columns and sidebars |
| Inverted index (BM25) over page text and headings | Page routing, free-text citation lookup | Find relevant pages in a 5,000-page package without reading all of them |
| Aho-Corasick or a compiled regex set | One pass over a page for all label and cross-reference patterns | Scales with text length, not number of patterns |
| SimHash / MinHash with LSH buckets | Near-duplicate pages across revisions | Match changed pages without all-pairs comparison |
| Priority queue (heap) | Job ordering | Critical-path values first |
| Directed acyclic graph | Pipeline jobs and dependency invalidation | Re-run only what a change invalidates |
| Directed graph | Cross-references | Dangling and cyclic reference detection |
| Content-addressed store | Page artifacts | Idempotent, resumable, deduplicated |
| Streaming (iterator) readers | Large XLSX, large PDFs | Constant memory |

## 10. Where retrieval (RAG) fits

Decision: retrieval is a router and helper. It is not the core, and nothing is generated for the
officer.

Reasons:

- The task is verification of values against each other and against rules. Generated answers are where
  unsupported assertions enter, and the notice asks that generated content stay within what the sources
  support.
- Data touching the sample must stay local (decision D-14), which excludes hosted models.
- Your rule stays: retrieval proposes, the registry disposes.

Uses, each bounded:

- **Page routing.** BM25 over page text, headings and keywords, optionally with a local embedding model,
  to find where a structure or schedule is discussed. Output: page numbers only.
- **Citation and header resolution.** Map "as per IRC:SP:73-2018" to a registry id; map a header variant
  to a canonical field. Output: a registry id or field, accepted only if it exists in the registry or
  pattern file.
- **Prose-claim extraction (optional, off by default).** A small local model reads a passage and
  proposes a claim. The value is accepted only if the same characters appear in the source span, and
  the claim then faces the full skeptic. No value the model alone produces enters the ledger.
- **Officer search box (optional).** Keyword and semantic search across the package that returns page
  links, not answers. This is not a chat panel.

Better than a vector store for this problem: the ledger as a knowledge graph (structure → documents →
claims → anchors), already implied by entity resolution and the cross-reference graph.

## 11. Practical failure modes and responses

| Situation | Response |
|---|---|
| Package larger than memory | Streaming readers, tiling, per-page memory caps |
| One bad page stalls the run | Per-page timeout, mark failed, continue |
| Converter hangs or crashes | Timeout, kill process group, mark `convertible_failed` in the certificate |
| LibreOffice needs a writable profile | Provide a temporary writable directory (the compose file uses a read-only root filesystem, so mount a tmpfs for scratch and the converter profile) |
| Converters cannot be blocked by the Python socket guard | Run conversion and OCR workers with no network at the operating-system level (for example a separate container with networking disabled, sharing a volume). Verify by test. |
| Package contains duplicate files with different names | Hash dedupe; cite the first path, list the others |
| Same document in two revisions | Lineage and the revision test; no cross-revision CONFLICT without trusted revisions |
| Filename suggests one type, content another | Content suggester shows the disagreement; officer decides |
| BOQ with hidden rows or sheets | Reported; hidden quantities are flagged, not silently added |
| Numbers stored as text, 1,00,000, 12.5 lakh | Locale layer; original text preserved |
| Chainage ranges with typos or transpositions | Spine validation; limit and monotonicity checks |
| Existing versus design chainage mixed | Basis tag on every claim; basis test in the skeptic |
| Password-protected PDF | `encrypted` in the certificate; no guessing |
| Two extractors disagree | Second read decides only if it can be corroborated; otherwise INCONCLUSIVE |
| Rule card is stale | Provenance C stays Advisory; edition and window shown (existing) |
| Officer marks a rule "not useful" repeatedly | Circuit breaker (existing) |

## 12. Security and confidentiality

- Archive and file handling limits (S0) defend against zip bombs, path traversal and symlink tricks.
- XML-based formats (XLSX, DOCX, PPTX, KML) are parsed with entity expansion disabled.
- No macro, script or embedded executable is run.
- Extraction, conversion and OCR run in child processes with a timeout, memory cap and no network.
- Models and OCR language data are bundled in the image; the application downloads nothing at run time.
  `tools/fetch_public.py` stays outside the pipeline.
- The data directory stays local, gitignored and under the officer's control. Page crops and OCR output
  are derived from the sample and are covered by the same restriction on sharing.
- All outputs stay marked for officer review. Deployed mode stays read-only.

## 13. Workbench and API changes

UI:

- Package view: list of files with status; a strip per file with one cell per page, coloured by class and
  processing state; click a page to see its page map, extraction result and certificate state.
- Per-page actions: reprocess this page, set page class, set printed page number.
- Evidence panel: crops now show OCR confidence overlays and low-confidence values highlighted.
- Drawing viewer: page image with detected items as clickable boxes (title block, callouts, dimensions).
- Cross-reference panel: resolved and dangling references for a document.
- Revision view: which pages changed since the previous package.
- Certificate view: by file, page class and rule, with reasons for every unassessed item.

API (additions to `roadster/api/app.py`):

- `GET /api/projects/{id}/pages` (filters: file, class, status)
- `GET /api/projects/{id}/pages/{file}/{n}` (page map record and artifacts)
- `POST /api/projects/{id}/pages/{file}/{n}/reprocess`
- `GET /api/projects/{id}/xrefs`
- `GET /api/projects/{id}/lineage`
- `GET /api/projects/{id}/geo`
- Existing `GET /api/projects/{id}/coverage` extended with the page-class breakdown.

## 14. Assurance additions

The assurance engine already reports seeded-defect recall by family with intervals. Add:

- **Extraction accuracy card, by page class.** Field-level exact match against hand-labelled gold pages,
  per class (digital text, ruled table, borderless table, scanned, hybrid, drawing title block). Gold
  pages come from public NHAI and NHIDCL schedules and synthetic renderings. The confidential sample
  remains a frozen test set and is not used to tune thresholds.
- **Synthetic degradation tests:** render clean pages, then degrade (resolution, skew, noise, stamps,
  font size) and measure how accuracy falls. Report the degradation curve.
- **Metamorphic tests** added to the existing set: convert DOCX to PDF and compare ledgers; split and
  merge a table across pages; re-order pages; re-zip with different folder names; same content in XLS
  and XLSX.
- **New seeded-defect families** from section 6, with hard negatives for each (for example a legitimate
  cross-reference to an annexure that is genuinely supplied).
- **Performance report:** page map time per page, extraction time per class, memory peak, cache hit
  rate, resubmission time. All measured; no figure quoted before measurement.

Real and synthetic results stay in separate tables.

## 15. Deployment

- Docker image gains: a converter (LibreOffice), OCR engine and language data, geospatial libraries.
  Expect a much larger image; set the size and memory budget deliberately.
- Compose: keep the API on `127.0.0.1:8000` and `ROADSTER_MODE=REAL`; add tmpfs mounts for scratch and
  the converter profile; consider a second service for conversion and OCR with networking disabled.
- Resource settings (worker count, per-worker memory cap, page timeout, archive limits) go in one config
  file with documented defaults, overridable by environment variables.
- Verify with an image build, `docker compose config`, and a run on a representative package. The
  earlier result (the image builds and serves the API, P7-03, 11 Dec 2026) does not cover the new
  components.

## 16. Reconciliation with earlier documents

| Item | State | Action |
|---|---|---|
| Trained header classifier, calibrator, entity matcher (`docs/IDEA.md` §6.6) | The ML package was removed (commit 21c195d) | Decide: restore the small CPU models, or keep rule-based synonym and Fellegi–Sunter-free matching and document the accuracy and abstention rate. Record the decision. |
| Docling fallback, OCR for scans, vision on callouts | Named in `docs/IDEA.md`; not listed as built | Implement per S4, or remove the claims from any outward-facing document |
| `manifest.json` can set type, id, revision (D-08) | Open | Close in `packages.py`; treat the manifest as a displayed hint |
| UI template copy and extra routes (P-16, P-17) | Not verified | Verify before relying on the workbench for any demonstration |
| Docker image build for the new dependencies | Not verified | Verify after S1 and S4-O land |
| `docs/LIMITATIONS.md` | Exists | Add the "not read" list in section 7 |

## 17. Phased delivery

Order is by the largest practical gain per unit of work. Each phase has an acceptance check; numeric
targets are to be set after the first benchmark.

| Phase | Work | Acceptance |
|---|---|---|
| 1 | S2 page map; page-level cache and job graph; worker pool with timeouts and recycling; page-keyed certificate | Page map exists for every page of the sample; killing a worker mid-run loses only its page; second run on identical input extracts nothing |
| 2 | Local OCR fallback; garbled-font detection; hybrid detection; two-read rule for Critical/Major | Gold-page accuracy reported per class; no Critical or Major finding rests on a single OCR read |
| 3 | S0 safe unpack; S1 conversion (DOCX, XLS, CSV, images); unsupported formats in the certificate | Zip bomb and traversal tests rejected; converted files cite originals |
| 4 | Table stitching; borderless tables; sparse cell model; multi-row headers | Metamorphic test (split and merge a table across pages) passes |
| 5 | Cross-reference graph; revision lineage; close D-08; document-type suggester | Dangling-reference seeded defects detected with hard negatives clean; manifest can no longer set revision |
| 6 | Blocked comparison with interval index; unit and locale layer; Excel formula versus cached-value checks | Comparison cost grows near-linearly on a scaled synthetic package; unit mismatch family seeded and reported |
| 7 | Geospatial linear referencing; drawing title-block and callout parser; DXF reader | Alignment length and structure-chainage checks run on a package with an alignment file; title-block fields extracted on gold drawings |
| 8 | Optional: local vision model for raster drawings; DWG converter; officer search box | Vision values accepted only with OCR corroboration (tested) |

## 18. Scope limits (kept)

- No automated approval and no level-3 autonomy. The officer remains accountable.
- No general-purpose chatbot and no generated answers.
- No geometric drawing understanding, rate analysis, chart value extraction or photograph defect
  detection.
- No hosted AI service on anything derived from the sample.
- Nothing here has been implemented, benchmarked or verified on the sample. Treat every estimate as a
  hypothesis until measured.

## 19. Proposed decisions to record (numbering to be aligned with PLAN)

| # | Decision | Choice | Why |
|---|---|---|---|
| U-1 | Unit of work | (file hash, page), two passes | Efficient resubmission and bounded memory |
| U-2 | Who writes the ledger | One ingester process; workers write artifacts only | SQLite single writer, crash isolation |
| U-3 | Unsupported content | Always listed in the certificate with a reason | Never silent |
| U-4 | Format strategy | Convert to PDF/XLSX where possible; read DXF and geo natively | Fewer extractors to maintain |
| U-5 | Revision authority | Officer, then title block, footer, filename, metadata; manifest untrusted | Closes D-08, protects the revision test |
| U-6 | OCR agreement rule | Two agreeing reads for any Critical or Major value | Confusable digits |
| U-7 | Vision model | Optional, suggestion only, accepted when OCR corroborates | Keeps "no unsupported assertions" |
| U-8 | Retrieval | Router and resolver only; no generated answers | Verification, not Q&A |
| U-9 | Tuning data | Public and synthetic only; sample frozen | Honest accuracy card; confidentiality term |
| U-10 | Network isolation | OS-level for conversion and OCR workers | Python socket guard does not cover external converters |
