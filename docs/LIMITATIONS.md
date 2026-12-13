# Limitations

Prototype; confers no right or preference in any NHAI procurement.

Machine output in this product is marked MACHINE-GENERATED — FOR OFFICER REVIEW. The items below are what the code and the records do not yet show. Each one is open unless it says otherwise.

## 1. Measurement

- **No recall is measured.** The product prints "Recall: not measured" unless a labelled set exists in the private labels folder (`roadster/metrics/recall.py`). It checks only that the folder has a file. It never opens one. No labelled set is recorded in this repository.
- **No precision is reported yet.** Officer-verified precision is "none yet" until officer reviews are recorded. The sample triage (H-08) is not done.
- **No accuracy percentage is claimed anywhere.** See `docs/ACCURACY.md`.

## 2. Rules and sources

- **All four rule cards and both provisions are provenance C** (`registry/sources.md`). Provenance C is ADVISORY only (`policy/severity.yaml`). No primary source has been recorded. The fetch of the MoRTH letter returned an HTML page, not the PDF, and the web search returned HTTP 402 (P3-05). Open until H-07 and P3-13.
- **Shoulder-width provisions have no effective windows.** Every bid date therefore resolves to AUTHORITY_CONFLICT (P3-06). That outcome is the honest result of unsourced data, not a finding.
- **Three rule cards are DISABLED** (design speed against radius, maximum superelevation, gradient by terrain). They are not evaluated.
- **The authority rank is assumed**, not confirmed (`registry/sources.md`).

## 3. The public sample run

- The public run (run-6eb6e1e6f141, PUBLIC-01) read 3 public schedule PDFs and 236 pages, and produced **zero candidates and zero findings** (`docs/STATUS.md`). Zero findings is not evidence of a clean document (TODO P3-18).
- The recorded causes are: the document-id keys that stopped any cross-document match (P3-21, fixed, marked complete); a public set with no structure schedule or project limits, so the cross-document engines had no input (P3-22, open); and the third schedule's type (P3-19, open).
- Three of the 14 manifest rows are web pages, not PDFs (status NOT_PDF_text-html in `data/public/MANIFEST.csv`). The other 11 are PDFs with checksums in `data/public/`.

## 4. Reading the documents

- **Bare chainage forms abstain** (`12.480`, `Km 12/480`, `12/480`) when the cell has no chainage header. Only a chainage header lets them parse (P2-30). The `km.metres` group must be exactly three digits; `12.5` abstains (`tests/ledger/test_chainage_context.py`).
- **No OCR.** Only text layers are read (`roadster/ledger/confidence.py`). A scanned page with no text layer is not read, and coverage names each such page (asserted by `tests/extract/test_pdf.py` and the per-page extraction records).
- **KMZ and PPTX are read in a limited way.** KMZ placemarks and PPTX slide text become claims (`roadster/pipeline/extract.py`). The KMZ spacing engine uses a geometric helper outside Decimal (`roadster/engines/kmz/engine.py`), and its rule is ADVISORY in the policy. Slides are read as text only. The tests build their inputs in code (`tests/pipeline/test_structured_formats.py`).
- **Table anchors may carry default confidence.** PLAN §2.2 (P-6) recorded a default of 0.0 for table anchors. The adapter now uses the measured `table_confidence` (P2-26, closed). The workbook and flat-text paths are unchanged.
- **A page is classified but not routed.** The page map (`roadster/pagemap/map.py`) labels every page as digital text, scan, hybrid, drawing, broken font or blank, and the label is in `pagemap.json`. Nothing acts on it yet: every page is still read the same way, there is no OCR fallback for the scan/hybrid/broken-font classes and no drawing parser for the drawing classes (`TODO` U-2-01, U-7-01).
- **`PHOTO`, `ENCRYPTED` and `NOT_READ` are defined page classes that no page currently receives.** A photograph cannot be told from a scan without reading the pixels; an encrypted document has no pages to map; nothing is routed away from reading, so nothing is `NOT_READ`.
- **Evidence cells are empty for workspaces** (PLAN P-15). Not re-checked.
- **A page or document that was not read is recorded, not skipped.** Unreadable pages are named per document and per rule. What is still missing is a per-page-class certificate (which pages are drawings, scans or charts) — the page map records it, the certificate does not yet serve it (`TODO` U-1-04).
- **The package's own `manifest.json` cannot set document type, id, revision or page count** (closed 12 Dec, PLAN D-51). A file whose type is not confirmed takes its type from the filename rule; an unconfirmed type is `OTHER` and is not compared.
- **The third public schedule is typed OTHER**, and OTHER documents are not compared (`roadster/pipeline/run.py` notes). Its type decision is open (P3-19).

## 5. Cross-document keys

- Keys are built from the structure code or the chainage, not the document id (P3-21). The same structure in two documents now shares a key. A chainage key can also tie two different items at one location.
- **False-match risk is open** (P3-23). On the public run, two different items at the same chainage in different documents should not produce ATTR-DRIFT. This is not yet checked.

## 6. Confidence and AI

- **Confidence is categorical** (HIGH, MEDIUM, LOW), computed from anchor quality and refutation outcomes. It is never a probability (decision D-04).
- **No AI runs at runtime.** No model SDK is imported. The ML package was removed in commit `21c195d`. The scribe text is templated (`roadster/scribe/`).

## 7. Runtime and deployment

- **Deployed mode is read-only** and serves REAL mode only. Uploads, imports and runs are refused (`roadster/api/deploy.py`).
- **The Docker image is verified.** `docker compose build` succeeds and the container serves the API (P7-03, 11 Dec 2026). The image default is REAL, as compose sets.
- **Sample-run outputs stay outside the repository.** `roadster/sample_cli.py` writes them to the private folder (`ROADSTER_PRIVATE`, default `~/roadster-private/sample-run`), as AGENTS 4 requires.

## 8. Not built (roadmap, never claimed)

- A station-equation model (hard negative H01) and a width-definition field (H04). Both are strict xfails in the tests.
- A second-extractor re-read for the READ refutation.
- Drawings, GAD reading, and dimensions read from drawings.
- Rate analysis, geospatial checks beyond KMZ spacing, automated approval, a chat interface, and any hosted service.
- The residual-defect estimate from `docs/Idea.md` §6.10.
- Completeness rules keyed to the DPR checklist (`docs/Idea.md` §6.11).
- A consultant-level quality rollup.

## 9. The target architecture and its not-read list

The forward design is `docs/ARCHITECTURE-TARGET.md` (PLAN D-46, items in `TODO.md` P9). It is a target, not a description of this build. This section records, topic by topic, what the current code does not read or cannot check, so that a reader of the target design does not mistake it for the shipped product.

| Topic | Not read or not checked today |
|---|---|
| Package formats | Nested archives and encrypted archives are not unpacked. There are no compression-ratio or nesting-depth limits on a zip (S0 is partial: entry count, unpacked size and ratio limits exist in `roadster/workspace/limits.py`; nesting depth does not). |
| File formats | XLS, DOC, ODT, RTF, CSV, JPG, PNG, TIFF and DXF are not read. There is no format converter. Only PDF, XLSX, KMZ and PPTX are read. |
| Document types | The type is a filename suggestion plus the officer's confirmation. A file typed OTHER is not compared, and the count of findings it blocks is not shown on the coverage page. |
| Text | Reading order is the text layer's order; there is no XY-cut, no header/footer stripping, no watermark removal, no printed-versus-physical page number mapping and no section tree. |
| Tables | A ruled table is read by pdfplumber's lattice reader. A table with no ruling is read only where words line up in columns and a guard agrees (D-63); its cells carry confidence 0.6 and it is not measured on real DPR pages. A header wider than its column can be cut at the next column edge, and the guard cannot see that. |
| Drawings | Drawings are not read at all: no title block, notes, callouts, dimensions, legends or drawing-embedded tables. |
| Drawing elements | Nothing. There is no drawing parser and no symbol dictionary. |
| Scanned documents | No OCR. A page with no text layer is recorded as unreadable and appears in coverage with its page number. |
| Charts and graphs | Not detected as a class and not read. Values on a plot are never extracted. |
| Maps and geospatial | KMZ placemarks only. No KML lines, GeoJSON or shapefiles, no CRS handling, no linear referencing against an alignment, and no geometry-versus-chainage comparison. |
| Photographs and media | Not catalogued. No EXIF GPS or date, no thumbnail, no caption link to the chainage spine. |
| PDF variants | Encrypted or corrupt PDFs make the whole document UNREADABLE; there is no per-page recovery from that state. Hybrid pages are not distinguished from text pages. |
| Equations | Excel formulas are read as text, never evaluated. No unit layer, no recomputation of a shown calculation as a finding family. |
| Data inconsistencies | Only the rule families in `policy/severity.yaml`. No revision-mismatch, unit-mismatch, formula-versus-cached-value, hidden-row, cross-reference or geometric-chainage families. |
| Revisions and versions | The revision comes from the officer's confirmation or the filename, with no title block or footer read. There is no page lineage and no unchanged-page reuse. |
| Metadata and cross-references | File metadata is not read as a revision hint, and there is no cross-reference graph: a dangling "see Table 5.3" is not detected. |

Measured behaviour of the current build, for contrast: 236 public pages, 3,863 claims, 145 s, 0 findings (`docs/STATUS.md`).

Built since that run, and described in `docs/ARCHITECTURE.md` §11: the page map (every page classified and recorded), the content-addressed page store, and the page-level cache with per-chunk failure isolation. On a 45-page public document the second read of the same bytes fell from 27.5 s to 2.6 s because no page was re-parsed. Routing, OCR, the two-read rule, the link layer and page lineage are not built; the items are open in `TODO.md` P9.
