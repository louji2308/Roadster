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
- **No OCR.** Only text layers are read (`roadster/ledger/confidence.py`). A scanned page with no text layer is not read. Whether coverage names each such page is not verified.
- **KMZ and PPTX are read in a limited way.** KMZ placemarks and PPTX slide text become claims (`roadster/pipeline/extract.py`). The KMZ spacing engine uses a geometric helper outside Decimal (`roadster/engines/kmz/engine.py`), and its rule is ADVISORY in the policy. Slides are read as text only. The tests build their inputs in code (`tests/pipeline/test_structured_formats.py`).
- **Table anchors may carry default confidence.** PLAN §2.2 (P-6) records a default of 0.0 for table anchors, so finding confidence is weakly measured. Not re-checked.
- **Evidence cells are empty for workspaces** (PLAN P-15). Not re-checked.
- **The package's own `manifest.json` can still set document type, id and revision** (`roadster/workspace/packages.py`). Decision D-08 says it cannot. A file whose type is not confirmed takes its type from the filename rule. Open.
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
