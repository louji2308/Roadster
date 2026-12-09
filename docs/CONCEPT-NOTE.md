# Roadster: concept note

Prototype; confers no right or preference in any NHAI procurement.

Notice deliverable 1: a concept note on the proposed solution, methodology, technology stack and intended application. Source for the problem: the public notice for NHAI Hackathon 8.0 (`docs/Hackathon Notice.pdf`) and `docs/Idea.md` §1 and §3.

## 1. The problem

NHAI's notice describes a Detailed Project Report (DPR) of several thousand pages: reports, drawings, technical schedules, Bills of Quantities (BOQs), cost estimates and survey data. Review is largely manual, and the notice names four results of that:

- The volume cannot be read exhaustively, so review is sample-based.
- The quality of observations depends on the reviewing officer's experience and workload.
- Compliance with IRC Codes, MoRTH Specifications and circulars is checked by hand against a changing set of references.
- Quantities and costs are checked on a sample basis, so errors, duplicated items and inconsistencies often surface only at execution.

The notice asks for AI-enabled automation of these checks, with findings that are explainable, linked to their evidence, classified by severity, and marked for officer review (`docs/Hackathon Notice.pdf`, page 2).

`docs/Idea.md` §3 cites audit findings on the cost of these defects: CAG found ₹856.80 crore of change-of-scope spend on 23 NHAI PPP projects, of which ₹662.53 crore was attributed to deficient DPRs or feasibility reports (reference R11 in that file). These figures are quoted from `docs/Idea.md`. They were not re-checked for this note.

## 2. The solution

Roadster is a local workbench. An officer uploads a DPR package. The system reads every readable page, table, workbook, KMZ and slide, checks the values deterministically, tries to refute each candidate finding, and shows the result as evidence first. Nothing is preloaded.

## 3. Method

**Claim ledger.** Each value is stored with its source anchor: document, page, box or cell. Each claim has a basis (existing, design or unknown), a chainage in metres and a state (value, NIL, missing, unreadable or not supplied). Numbers are copied from source tokens and parsed with `Decimal`.

**Chainage spine.** Chainages are parsed to metres and compared on one axis. Existing-basis and design-basis values are kept apart, so a legitimate difference is not reported as drift.

**Contract precedence.** The model agreement's conflict rules (`docs/Idea.md` §6.2) are encoded in `registry/precedence.yaml`: schedules over annexes, the issue-relevant schedule over another, Schedule D over the drawing description, words over numerals, and Clause 1.3 arithmetic (two decimal places, round half up). If no single schedule governs a conflict, the engine reports "precedence ambiguous" and abstains. At DPR stage the engine predicts how the executed clause would resolve it; it does not decide.

**Deterministic engines.** Eighteen rule ids cover arithmetic, numerals against words, derived length, chainage order and limits, interval gaps, counts, attribute drift, basis mixing, edition citations, code limits (from four rule cards), BOQ checks, workbook error cells, project identity and KMZ spacing. Each engine emits candidates only. The rules and their tests are in `docs/VALIDATION.md`.

**The Skeptic.** Each candidate faces seven refutation tests: basis, revision, definition, read, provision, subtotal and rounding. A test can downgrade a finding to INCONCLUSIVE or reclassify it as a legitimate difference. The Skeptic then gives one of six verdicts. Severity comes only from `policy/severity.yaml`. CRITICAL or MAJOR needs provenance A or B for the governing source, two agreeing reads, and no refutation that fires. Rule cards with provenance C can reach ADVISORY only.

**Evidence-first workbench.** The officer sees two source crops side by side, the extracted values, the governing source and a suggested action. Each finding carries the marking MACHINE-GENERATED — FOR OFFICER REVIEW. The officer records one of five statuses: OPEN, CONFIRMED, NOT_USEFUL, RESOLVED or FOLLOW_UP. The letter and workbook exports carry the same marking.

**Honest accuracy.** Precision is officer-verified only: confirmed divided by confirmed plus not useful, with a Wilson 95% interval, and "none yet" until reviews exist. Recall is printed as not measured unless a labelled set exists outside the repository. A coverage certificate lists, per rule, what was eligible, checked, unassessed and reviewed, and names unreadable pages. No accuracy figure is claimed in this note. See `docs/ACCURACY.md`.

**No AI at runtime.** No model decides compliance, arithmetic, severity or precedence. No model is called. A model would not supply clause text, numbers or severity (`docs/Idea.md` §6.7).

## 4. Technology stack

From `pyproject.toml` (Python 3.12 or later):
- API and data: FastAPI, Uvicorn, Pydantic v2, PyYAML, jsonschema, python-multipart.
- Reading documents: pdfplumber (text layers), pypdfium2 (page rendering and crops), openpyxl (workbooks), python-pptx (slides), zipfile and XML.
- Ledger and output: SQLAlchemy 2 on SQLite (per-run ledger), reportlab (PDF letter), openpyxl (XLSX workbook).

From `ui/package.json`:
- Workbench: React 18.3.1, react-router-dom 7, Vite 7, TypeScript 5.9, Tailwind CSS 4.
- Tests: pytest (Python), Playwright (end-to-end).

Deployment: Docker Compose defines one local service bound to 127.0.0.1 (`docker/compose.yaml`). The image build is not yet verified (P7-03). No cloud service, no hosted OCR, LLM, vector or GPU service is used.

## 5. Intended application

Roadster is meant to assist the DPR Cell and appraisal officers. It reads a package, lists observations with their evidence, and exports a letter and a workbook keyed to the project code. The officer decides. The system never approves, and it does not replace the Principal and Domain Experts or the Appraisal Committees (`docs/Hackathon Notice.pdf`, page 2).

## 6. Status

- The pipeline runs end to end on the three public schedule PDFs. It produced no candidates and no findings. The reasons are recorded in `docs/LIMITATIONS.md` §3.
- Known-answer tests: 50 passed and 2 xfailed on 9 Dec 2026 (`docs/VALIDATION.md`).
- Open: the sample run and officer triage (H-08), the rule-card sources (H-07), the demonstration (H-09), and the Docker build (P7-03).

Sample DPR material is never committed, never sent to any service, and never used for training or tuning (`docs/DATA-HANDLING.md`).
