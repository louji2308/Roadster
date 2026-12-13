# Roadster — Final Plan

Status: ACTIVE · Version 2.0 · 8 Dec 2026 (IST)
Owner: H (Loujan). Executor: one agent session at a time, driven by `TODO.md`.
Companion files: `TODO.md` (what to do, with states) · `AGENTS.md` (how to work) · `docs/IDEA.md` (what NHAI asked for and why).

This file is the single plan. If another document disagrees with it, this file wins until H changes it. Every change is logged in §10.

---

## 1. What Roadster is, in its final form

A local-first workbench for reviewing a real highway Detailed Project Report.

1. An officer uploads a DPR package (zip or folder). Nothing is preloaded.
2. The system extracts every page, table, workbook, KMZ and slide that it can read. Each value is kept with its source anchor (document, page, box or cell). Unreadable material is recorded as unreadable, not skipped.
3. Deterministic engines compare values inside and across documents: schedule arithmetic (Clause 1.3 rounding), numerals versus words, chainage order and limits, cross-document counts and attributes, workbook error cells, project identity, and rule cards with provenance.
4. Each candidate finding must survive the refutation tests (Skeptic). Severity comes from a policy file, not from a model.
5. The officer sees evidence first: two source crops side by side, extracted values, the governing source, the suggested action and a MACHINE-GENERATED marking. Review actions persist.
6. The officer exports a one-page review dashboard (PDF), a detailed letter (PDF) or a workbook (XLSX), each marked for officer review.
7. Accuracy is reported only from real evidence: officer-verified precision on the run, coverage certificate, runtime and abstention. Recall is stated as not measured unless a labelled set exists.

Hard rules for the final product:
- No seeded, synthetic, mock or hard-coded findings, claims, rules, metrics or demo data anywhere in the product path.
- No AI service at runtime. No model decides compliance, arithmetic, severity or precedence.
- No network calls for document processing. No AWS, no hosted OCR, no hosted LLM.
- The sample never leaves the human's machine and is never in git.

---

## 2. Review: what is wrong today

Evidence: read-only audits on 8 Dec 2026 (code reality, repository hygiene, contracts and documents) plus direct reading of the owner documents. Paths are repository-relative. No sample content was opened.

### 2.1 Confidentiality (highest priority)

| ID | Finding | Evidence | Risk |
|---|---|---|---|
| C-1 | Sample-named copies sit in the repo root: `roadster-stage-80qz7hm6/` and `roadster-stage-ttx7zr08/` (21 numbered files each). They are untracked and not in `.gitignore`. | `git status --untracked-files=all` | A plain `git add -A` commits the sample. |
| C-2 | The sample folder sat inside the repo working tree (`Demo/`, a folder whose name carries the project identifier). Only `Demo/NH*/` was ignored. AGENTS §2.1.1 says the sample lives only in `~/roadster-private/`. | `.gitignore:5`, directory listing | Violates the constitution; one bad rule change exposes it. |
| C-3 | Sample-derived outputs sit in the repo: `submission/private-outputs/` (run.json, findings.json, a private report). | directory listing | Gitignored, but inside the working tree. |
| C-4 | `$TEMP/` is a 168 MB folder created by a broken path expansion. It contains a git worktree. | directory listing; `git worktree list` | Junk that can carry data into a commit. |
| C-5 | `docs/sample/` (gitignored) holds public references and "human-supplied documents" mixed together. | `.gitignore:33` | Mixed classification. |
| C-6 | Two signed waivers in `orchestration/decisions.md` (DP-06-WAIVER and DP-06-WAIVER-3) authorise agents to read the sample. The results were to stay in `submission/private-outputs/`, which is inside the repo. | `orchestration/decisions.md` lines 1–6 | Conflicts with AGENTS §2.1.2 and with your instruction to protect the sample. |
| C-7 | AWS (Mumbai sealed zone, S3, KMS, EC2 GPU, Terraform, CloudTrail) is the described architecture. Tools §5–§8 says the sample goes to AWS once NHAI confirms. Idea D14 says local. DP-02 says local-only. | `docs/Architecture.md` §2–§9; `docs/Tools & technologies.md` §4–§7; `docs/IMPLEMENTATION_PLAN.md` DP-02 | AWS is a third party. Your instruction: never confuse it with a safe place for the sample. |
| C-8 | The Vercel production URL is public and serves synthetic data (`/api/meta` reports SYNTHETIC; no pipeline run). | `docs/CURRENT-STATE.md` Deployment | Publishes the synthetic demo you did not want. |
| C-9 | `docs/submission/deploy.md` records the GitHub repository as public "per owner". AGENTS §2.1.7 requires your explicit written approval and a confidentiality scan first. | CURRENT-STATE open decision 5 | Possible unapproved publication. |
| C-10 | `ui/src/assets/` holds five reference images (Design.png, Home page.png, Image.png, Image1.png, Road.png, 2–3 MB each), untracked. AGENTS §2.3 forbids using reference-PDF images as product assets without your direction. | directory listing | Unapproved asset use. |
| C-11 | Git history has not been checked for sample paths. CURRENT-STATE says so explicitly. | CURRENT-STATE Confidentiality | Unknown exposure. |

### 2.2 Product truth (the product is not yet the product you asked for)

| ID | Finding | Evidence |
|---|---|---|
| P-1 | The default and first project is a seeded synthetic demo (`fixtures/synthetic/seed-0`, 66 findings, 23 seeded defects). The workbench opens on it. | `roadster/api/store.py:101`; `ui/src/api/workspace.ts:14-21` |
| P-2 | `roadster/api/mock.py` (709 lines of hand-written SYN-* data) backs claims, coverage, spine, rules, unmapped headers and demo evidence. | code-reality audit §b |
| P-3 | `GET /api/rules` returns four hard-coded rule cards (`mock.RULES`) for every project. Their provenance says A/B and cites provisions that do not exist in the registry. | `roadster/api/store.py:105`; `roadster/api/mock.py:99-132`; `api/app.py:572-574` |
| P-4 | Every real finding is labelled `mode: SYNTHETIC`, because the engines are built with `Mode.SYNTHETIC`. The run and the export say REAL. | `roadster/pipeline/engines.py:79`; `roadster/skeptic/engine.py:140` |
| P-5 | KMZ and PPTX are accepted, classified as readable, and then returned as NOT_TABULAR. Their parsers and claim builders have no caller. The KMZ spacing check and the PPTX identity check cannot fire on a real upload. | `roadster/pipeline/extract.py:240-241`; `engines/kmz/claims.py:44`; `engines/identity/claims.py:55` |
| P-6 | Table anchors default to confidence 0.0, and several claims hard-code confidence 1. The finding confidence is therefore unmeasured. | `roadster/ledger/claims.py:99`; `pipeline/extract.py:246-251`, `:460` |
| P-7 | Severity is capped at MAJOR for everything, and CRITICAL is unreachable, because the Skeptic runs with an empty context and never loads the registry. | `roadster/skeptic/engine.py:153`; `verdict.py:42-44` |
| P-8 | All four rule cards and all provisions are provenance C, three are DISABLED, and `registry/sources.md` says no primary source is recorded. Yet the run raises 64 MAJOR findings. This breaks AGENTS §2.2 and Idea §6.5. | `registry/rulecards/*.yaml:7-8`; `registry/sources.md:3`; CURRENT-STATE known issue 3 |
| P-9 | 33 engine and Skeptic lines carry the seeded defect codes D10, D11, D15, D17–D20 as logic. `policy/severity.yaml:23-42` is keyed on D01–D20. | code-reality audit §b |
| P-10 | The calibrator artifact is absent, and the calibrator audit reports NEEDS WORK. The training code uses synthetic packages. | `roadster/ml/training.py:36-47` |
| P-11 | Document type is decided by filename regex. An unmatched DPR file becomes OTHER and silently drops out of the structure, TCS and cost engines. | `roadster/workspace/classify.py:24-34`; `pipeline/extract.py:369-377` |
| P-12 | Extraction heuristics are tuned to one wording (cost labels, chainage phrases, IRC regex, the `[A-Z]{2}-\d{2}` code). Unknown wording abstains quietly rather than failing loudly. | `pipeline/extract.py:43-48, 310, 354-355, 367, 391-398` |
| P-13 | The uploaded zip's own `manifest.json` can set mode, document type and revision. A real package can therefore label itself SYNTHETIC or choose its own type. | `roadster/workspace/packages.py:68-84, 107-110` |
| P-14 | Workspace runs record `seed: 0`. | `roadster/pipeline/run.py:115, 179`; `roadster/workspace/run.py:54` |
| P-15 | Evidence cells are always empty for workspaces. | `api/app.py:480-484` |
| P-16 | The live UI shows template sample copy for unbound items ("Synthetic", "BR-04", a fixed chainage, fixed times). Template-only routes are mounted. | `ui/src/pages/landing/template/TemplateScreen.tsx:58`; `ui/src/pages/workbench/route-b/templateSheets.ts:3-4` (7,524 lines); `App.tsx:105-127` |
| P-17 | The UI has four or five competing prototypes: route-a…e branches, `route-b` templates, `extra/template` and `landing/template` screens. Only one should survive. | git branches; `ui/src/pages/*/template/` |
| P-18 | `/api/meta` mode and the store mode come from different sources. With `ROADSTER_MODE=REAL`, meta says REAL while findings say SYNTHETIC. | `api/app.py:89-94`; `roadster/api/store.py:97` |
| P-19 | The default accuracy page shows seed-0 numbers. Recall 14/23, precision 1/65 source-validated. | `api/app.py:564-570`; CURRENT-STATE |
| P-20 | Tests: 9 directories depend on the synthetic generator or the seed-0 fixture. Real PDF behaviour is only tested on synthetic renders. | code-reality audit §d |
| P-21 | Deployed mode is read-only and synthetic. The pipeline is disabled there. | `api/deploy.py`; `api/index.py` |
| P-22 | The fresh-clone test recorded NOT PASSING and was not re-tested. The submission zip is stale (commit 49e5993, predates upload and export). | CURRENT-STATE Tests |

### 2.3 Governance and process (why the agents drifted)

| ID | Finding | Evidence |
|---|---|---|
| G-1 | Deadline conflict. The Notice PDF says final submission **07.12.2026 11:00 AM**, which has passed (today is 8 Dec). AGENTS, README and CURRENT-STATE say **Mon 14 Dec 2026 11:00 IST, "per owner"**. No written extension is in the repository. | `docs/Hackathon Notice.pdf` p.3; AGENTS §0; README L76 |
| G-2 | The constitution (AGENTS.md, about 420 lines) describes a four-role, multi-session apparatus with lanes, claims, a comms branch, channel files, roster and lane reports. Its state is stale or empty. `orchestration/progress.md` is 0 bytes. P4 and P5 plan files do not exist. This is the drift you observed: each session re-read a long, changing rulebook and re-invented scope. | `AGENTS.md`; `orchestration/` |
| G-3 | About 100 git worktrees, about 150 local branches and about 140 remote branches. Many are `claim/*` mutex refs and UI experiments. | `git worktree list`; `git branch -a` |
| G-4 | Your source documents are **untracked**: `docs/Idea.md`, `docs/Architecture.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/Tools & technologies.md`, `docs/WORKFLOW.md`, `docs/Hackathon Notice.pdf`, `docs/HTML Template.html` (27 MB), `docs/Figma Design Template.pdf` (25 MB), `orchestration/decisions.md`. A disk failure would lose them. | `git status --untracked-files=all` |
| G-5 | `DESIGN.md` does not exist at the root, although AGENTS §1, §11, IMPLEMENTATION_PLAN and WORKFLOW all depend on it. `docs/Design.md` is 0 bytes. DP-UI-OVERRIDE (7 Dec) supersedes DESIGN.md with the HTML and Figma templates, but AGENTS was not updated. | `orchestration/decisions.md` lines 1–6 (DP-UI-OVERRIDE) |
| G-6 | The locked decisions DP-01…DP-18 (IMPLEMENTATION_PLAN §3) were supposed to be seeded in `decisions.md`. The file holds three waivers and the UI override, not the decisions. | `orchestration/decisions.md` |
| G-7 | Three plans disagree on the deadline and the scope: IMPLEMENTATION_PLAN ("Mon 7 Dec"), AGENTS ("Mon 14 Dec"), Idea ("final submission 7 Dec"). | files named |
| G-8 | `docs/Architecture.md` ends with "INTERNAL TEAM NOTES — remove everything below before submission" (sections A–G). It includes a stale AWS critical path and an email plan. `docs/Tools & technologies.md` has an email to the organisers. Both must not ship. | file tails |
| G-9 | `docs/WORKFLOW.md` is a screen and motion specification, not a workflow. Its typography rule (≤ 6 font files) conflicts with the 24 font files in `ui/dist/assets/`. | `docs/WORKFLOW.md` §1.3; `ui/dist/assets` |
| G-10 | 19 lane reports in `docs/reports/` and 16 files in `docs/submission/` duplicate or contradict each other. Their numbers differ (for example README says 14/23 recall and H05 "not silent"; CURRENT-STATE says "6/7 silent"). | `docs/reports/`; `docs/submission/`; README; CURRENT-STATE |
| G-11 | `Makefile` `demo` and `e2e` targets run the seed-0 synthetic package. The `sample-*` targets are correct in intent but depend on the removed generator. | `Makefile` (code-reality audit §b) |

### 2.4 Hygiene

| ID | Finding |
|---|---|
| H-1 | Junk: `$TEMP/` (168 MB), `.hypothesis/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, `__pycache__/` for three Python versions, `artifacts/ui-review/` (screenshots of the synthetic UI), `artifacts/e2e/`, `artifacts/assure/`. |
| H-2 | `.env.local` exists and is empty (0 bytes). It is ignored. Delete it. |
| H-3 | `docker/` has a Dockerfile and compose file that have not been verified. Decide: verify or delete. |
| H-4 | `submission/roadster-source.zip` and `submission/sanitisation-report.txt` are tracked and stale. Rebuild at the end, do not keep the old pair. |

---

## 3. Decisions taken now

I took these as the senior engineer on this project. Each is reversible by H through §10. Items that need H's own action are in §6, with a default.

| ID | Decision | Reason |
|---|---|---|
| D-01 | **One executor.** The O/W/V role apparatus, lanes, claims, comms branch, channel files, roster and lane reports are retired. One session works from `TODO.md`. Read-only audits may use subagents; they never edit the repo. | G-2, G-3. The drift came from the apparatus. |
| D-02 | **Local-only.** Nothing is processed in AWS or any other cloud. AWS is removed from the architecture, the tools list, the deployment story and the submission. The only remote is git (code and docs only, never sample content). | C-7. You called AWS a third party; the sample is confidential. Idea D14 and DP-02 already said local. |
| D-03 | **No seeded or synthetic product data.** Delete the synthetic generator, the seed-0 demo, the mock API, the UI fixtures and the template sample copy. Unit tests may build tiny inline inputs in code. Those inputs are test code, never shipped as a project, never shown as results. | P-1…P-3, P-16, your instruction. |
| D-04 | **No AI at runtime.** The scribe is templated and checked against an evidence payload. The three ML pieces are removed from the product path until they can be trained on real labelled reviews. Confidence is a categorical level computed from measured anchor quality and refutation outcomes, and it is never called a probability. | DP-05 kept; P-10. |
| D-05 | **Honest accuracy.** The accuracy page reports (a) officer-verified precision on a run, with a Wilson 95% interval, computed only from recorded review actions; (b) known-answer tests on public or inline cases; (c) coverage, abstention, runtime; (d) recall as "not measured". No seed numbers appear anywhere. | Notice deliverable 4; your instruction. |
| D-06 | **Severity rule.** CRITICAL and MAJOR require provenance A or B for the governing rule, and two agreeing reads, and survival of every applicable refutation test. Otherwise MINOR or ADVISORY. Severity comes only from `policy/severity.yaml`, keyed on rule IDs, not on synthetic defect codes. | AGENTS §2.2; Idea §6.5; P-7, P-8. |
| D-07 | **Rule cards.** Keep four (shoulder width with edition timeline, design speed versus radius, maximum superelevation, gradient by terrain). A card is active only if its values cite a public primary source with URL, page and date. Licensed IRC text stays provenance C until H supplies it. Provenance C is ADVISORY only. | DP-10; Idea F4. |
| D-08 | **Mode is a property of the run,** REAL for every upload. The manifest inside an uploaded package cannot change mode, type or identity; it is recorded as metadata only. | P-4, P-13. |
| D-09 | **Document type is explicit.** The intake asks the officer to confirm each file's type, with a suggestion from the filename. An unknown type is shown in coverage, and the findings it blocks are counted. | P-11. |
| D-10 | **UI source** is `docs/HTML Template.html` and `docs/Figma Design Template.pdf` (DP-UI-OVERRIDE). DESIGN.md is superseded and not recreated. The product implements the screens the product needs, faithful to the template. Unbound fields show "not reported", never template copy. | G-5, P-16, P-17. |
| D-11 | **One UI.** The route-a…e branches and `route-b` template sheets are deleted. The surviving UI is built from the HTML template sheets that map to real screens (see TODO P4). | P-17. |
| D-12 | **One set of docs.** `README.md`, `PLAN.md`, `TODO.md`, `AGENTS.md`, and `docs/`: `IDEA.md`, `ARCHITECTURE.md`, `VALIDATION.md`, `ACCURACY.md`, `LIMITATIONS.md`, `CONCEPT-NOTE.md`, `DATA-HANDLING.md`, `DEMO.md`, `UI-MAP.md`, `STATUS.md` (measured results, regenerated), `modules/*.md` (one per package). Everything else is deleted or archived in git history. | G-4, G-10. |
| D-13 | **Source documents are committed.** Owner documents (Idea, Notice PDF, HTML and Figma design sources, the two decision files) go into git. The design sources exceed 5 MB; this is an approved exception recorded here. | G-4. |
| D-14 | **Repository hygiene.** Only `main` is kept. Before any branch or worktree is deleted, a bundle of all refs is written to `~/roadster-archive/`. Merged branches are then deleted. Unmerged branches are deleted only after the bundle is verified. | G-3. |
| D-15 | **Deadline working assumption.** Work to **Mon 14 Dec 2026, 11:00 IST** (owner statement), with an internal upload target of **Mon 14 Dec 08:30 IST** and code freeze **Sun 13 Dec 18:00 IST**. H must confirm this against written evidence (H-01). | G-1. |
| D-16 | **Sample access default: blind.** Agents do not open sample content. The waivers stay on file but are not used. H runs the sample commands and returns structure-only summaries. | C-6; your confidentiality requirement. |
| D-17 | **Sample location.** The sample and sample-derived folders are moved out of the repo working tree to `~/roadster-private/` by path-only moves, then the repo is checked for any sample-named path. | C-1, C-2, C-3, C-4. |
| D-19 | **Docker is kept.** docker/compose.yaml validates with docker compose config; the image build is verified at code freeze (P7-03). Compose sets ROADSTER_MODE=REAL. | Decision recorded at P1-20. |
| D-20 | **Internal rules are primary.** A rule with no rule card (arithmetic sums, numerals against words, chainage order, counts, attribute drift) checks the DPR against its own numbers. Its governing source is the DPR itself, so it is graded provenance A and may raise MAJOR or CRITICAL under D-06. Rule-card rules take the card's provenance. | Decided at P2-13 so that real findings can carry severity honestly. |
| D-21 | **Categorical confidence replaces the number.** Finding.confidence (a float) is removed and replaced by confidence_level HIGH/MEDIUM/LOW (roadster/skeptic/verdict.py). It is a breaking contract change, made before any external consumer existed. contracts/VERSION stays 1.1.0 until the P7 freeze, where the version is bumped and the change log is written. | Decided at P2-15; the probability reading was dishonest for a rule-based score (D-04). |
| D-22 | **Review status is CONFIRMED.** The review status enum keeps the name CONFIRMED (used by the contract, the README and the schema) instead of CONFIRM from the first plan list. The starting state OPEN stays. NOT_USEFUL requires a reason code. | Decided at P2-22 to avoid contract churn; no behaviour is lost. |
| D-24 | **Accuracy contract replaced.** The accuracy fields of the scoreboard (sample_size, recall, false_positives, false_negatives) are seed-era and are replaced by honest fields (reviewed, confirmed, not_useful, precision or none, interval, recall statement). Approved 9 Dec in principle; applied under P5-10. | PLAN D-05. |
| D-25 | **Template is the design rulebook.** DP-UI-OVERRIDE (7 Dec) supersedes DESIGN.md. tools/design_lint.py must follow the template; the old bans on gradients and box-shadow came from the superseded design file and are removed when P4 touches the lint. | Decided 9 Dec at P4-02: the template itself uses both features. |
| D-26 | **Kit tokens stay.** Spacing, type, radius, band, sticker and verdict tokens that the template does not define remain as they are; kit.css depends on them. | Decided 9 Dec at P4-02; reversible if H prefers template-only values. |
| D-27 | **History rewritten for sample identifiers (approved 9 Dec).** Project names and a page-count string in committed history were replaced with placeholders with git filter-repo, and main, p1-clean-slate and tags were force-pushed. GitHub still keeps read-only pull-request refs (refs/pull/*) to old commits until GitHub support purges them. Backup bundles are private. | Owner decision P0-09b. |
| D-28 | **Mode and severity defaults.** default_max_without_provenance becomes MINOR (approved). | Owner decision P2-28. |
| D-29 | **Contract additions approved:** Finding prediction flag (P2-32), reason text on unreadable claims (P2-34), rule-card source in the API (P2-35), and page_count served on package files (P4-22). Each is additive. | Owner decisions, approved 9 Dec. |
| D-30 | **Precedence rows without data are removed** from the spec (agreement over referred documents; written over scaled), with this log entry as the record (approved). | Owner decision P2-31. |
| D-31 | **Abstentions are recorded as a coverage-level 'abstained' entry**, not a finding and not silent (approved). | Owner decision P3-17. |
| D-32 | **New DocType SCHEDULE_SET** for documents titled 'Schedules (A, B, C & D)' (approved). | Owner decision P3-19. |
| D-33 | **Spine screen is cut** for this submission (P4-09), recorded in docs/UI-MAP.md. | Owner decision P4-09. |
| D-34 | **Fonts:** keep Inter for body text; drop Antonio if nothing renders it (approved). | Owner decision P4-21. |
| D-35 | **Source archive excludes orchestration/ and docs/archive/** (approved). | Owner decision for P7-07. |
| D-36 | **Contract version 1.2.0 (approved 10 Dec).** The additive fields and the AccuracyMetrics shape change made after 1.1.0 are recorded as 1.2.0 in contracts/VERSION, openapi.yaml, contracts/__init__.py and the fixtures. No external client existed, so the minor bump is recorded with the AccuracyMetrics change named. | Owner decision, contract version at freeze. |
| D-37 | **Archive size check and archive storage (11 Dec).** The two owner design sources (docs/HTML Template.html, docs/Figma Design Template.pdf; DP-UI-OVERRIDE) are allowed by name in the archive check; the 5 MB rule stays for everything else. The submission zip is git-ignored and not tracked, so each rebuild does not add a 36 MB binary to history. The sanitisation report stays tracked. | Reversible; logged in the 11 Dec freeze work. |
| D-38 | **Shoulder provision (approved 11 Dec).** The 4 Jun 2024 MoRTH circular is the current shoulder source for bids received about 60 days after issue (from early Aug 2024). The 17 Jul 2020 letter and IRC:SP:73-2018 are kept as earlier editions, selected by bid date (P3-16). | Owner approval, 11 Dec. |
| D-39 | **Provenance grades (approved 11 Dec).** MoRTH circulars and letters: grade A. IRC standards: grade B. Applies to the four rule cards once their provisions are added (P3-05). | Owner approval, 11 Dec. |
| D-40 | **IRC text is local only (approved 11 Dec).** IRC:SP:73-2018 stays in data/public/ (git-ignored), not in git and not in the archive. Only values and page references are recorded in registry/sources.md. | Owner approval, 11 Dec. |
| D-41 | **Synthetic mode removed (decided 11 Dec by the executor on the owner's instruction).** The product has one mode, REAL. Mode.SYNTHETIC, the *.synthetic.json fixtures and the UI SYNTHETIC branches are removed; test fixtures are built in code. Breaks contract enum compatibility: version bump at freeze (owner to confirm the number). | D-03; AGENTS 2.3. P1-37. |
| D-42 | **Radius rule uses terrain class (decided 11 Dec).** RC-DESIGN-SPEED-RADIUS (minimum radius) reads the terrain-class minima from the sources (MoRTH 302.11 1984 and IRC:SP:73-2018 Table 2.5), with the edition by bid date. The design-speed cross-check (R = V^2/127(e+f)) becomes a separate rule, stays DISABLED until a DPR states design speed in a sourced field. | The sources give terrain classes only; a DPR may not state design speed. |
| D-43 | **Shoulder card: three editions, by bid date (decided 11 Dec).** RC-SHOULDER-WIDTH lists PROV-SHOULDER-OPEN-MORTH-2024 (current, from 3 Aug 2024), PROV-SHOULDER-OPEN-MORTH-2020 (until 2 Aug 2024) and PROV-SHOULDER-OPEN-SP73-2018 (earlier edition). The 2020 and 2024 provisions do not overlap, so the shipped data never produces an AUTHORITY_CONFLICT; the conflict tests in tests/registry/test_compliance_engine.py are rewritten on inline provisions that overlap on purpose, to keep testing the resolver's conflict path. | Executor decision on the owner's instruction; resolves P3-16 once the tests are rewritten. |
| D-44 | **Radius governed by IRC:SP:73-2018 (decided by owner, 11 Dec).** Minimum radius uses the 2018 standard (plain and rolling 250 m; mountainous and steep 75 m) from its issue. MoRTH 302.11 (1984) is the earlier edition, ending 31 Dec 2017. The 2018 issue day and month are not printed on the cover; 1 Jan 2018 is a placeholder. IRC:73-2023 was not obtained (paid or unavailable). | Owner decision, 11 Dec 2026. Closes P3-27. |
| D-45 | **Owner recommendations accepted (11 Dec).** (1) Contract version 2.0.0: removing the SYNTHETIC enum value is breaking. (2) RC-SHOULDER-WIDTH stays ADVISORY_ONLY. (3) Superelevation and gradient provisions from IRC:SP:73-2018 (grade B); cards DISABLED. (5) The consistency check abstains when the bid date is missing. (6) Precedence rows agreement_over_referred_documents and written_dimension_over_scaled_dimension removed from registry/precedence.yaml. (7) Freeze tag on Sunday 13 Dec 2026, 18:00 (not yet placed). (8) The 2018 day and month placeholder is accepted and flagged. (9) The archive includes the two design sources. (10) The zero-finding public run is presented as is. (4) Packages naming more than one road: refuse with a reason. NOT YET IMPLEMENTED (P3-26). | Owner recommendations, 11 Dec 2026. |
| D-46 | **The target architecture is a separate document (12 Dec).** The upgraded design the owner supplied on 12 Dec is stored as `docs/ARCHITECTURE-TARGET.md`, tagged TARGET DESIGN, and is tracked item by item in `TODO.md` P9. `docs/ARCHITECTURE.md` stays the as-built record; lines move from the target file into it only when the item is implemented and verified (U-1, U-3). | The target file and the as-built file answer different questions; merging them early would repeat the drift that produced the inconsistency this plan was written to fix. |
| D-47 | **Unit of work is (file hash, page), two passes (U-1).** Page map first, extraction second, both cached content-addressed under `(file_sha, page_index, extractor, version)`. | The step-level cache reruns the whole extract step for one changed file; page-level caching also gives resubmission a cost proportional to changed pages. |
| D-48 | **One ledger writer (U-2).** Workers return page artifacts; only the ingester process loads claims into `ledger.sqlite`. | SQLite has one writer; a worker crash then loses one page, not the run. |
| D-49 | **Unsupported content is never silent (U-3).** Every file and page that was not read appears in the coverage certificate with a reason (`unsupported_format`, `unreadable`, `not_requested`, `out_of_scope`). | AGENTS §2.6 and PLAN D-06: a missing check is a visible gap, never a pass. |
| D-50 | **Format strategy (U-4).** Convert DOCX/XLS/ODS/CSV to PDF/XLSX where a converter is available; read DXF and geospatial formats natively. DWG stays unsupported until a converter is chosen and its licence checked. | Fewer extractors to maintain; DWG licensing is not resolved and is not guessed. |
| D-51 | **Revision authority (U-5, closes D-08).** Revision sources, in order: officer-confirmed, title block, header/footer, filename, file metadata, then `manifest.json` as a displayed hint only. The package manifest can no longer set document type, document id, revision or page count. | P-13 and the 11 Dec audit: the bypass survived P2-03 in `roadster/workspace/packages.py`. |
| D-52 | **Two agreeing reads for Critical or Major (U-6).** A value feeding a CRITICAL or MAJOR finding needs a second independent read (second parser, second OCR engine, or the hybrid page's hidden layer). One read can never be enough. | Confusable digits (6/9, 0/8, 1/7) and a dropped decimal are the realistic risk in scanned schedules. |
| D-53 | **Vision and retrieval stay bounded (U-7, U-8).** A local vision model may propose; a value enters the ledger only when OCR corroborates the same characters. Retrieval is a router and resolver that returns page numbers and registry ids, never generated answers. | Keeps "no unsupported assertions" and the no-hosted-AI rule (D-02, D-04). |
| D-54 | **Tuning data is public and synthetic only (U-9).** Thresholds (page classes, garbled ratio, stitch tolerance, chainage buckets) are tuned on `data/public/` documents and pages rendered in tests. The confidential sample is a frozen test set and is never used to tune. | The confidentiality term; also the only way an accuracy card can be honest. |
| D-58 | **A finding states the rounding its evidence used (closes P2-18).** `Finding.rounding` carries the stage, the decimal places and `ROUND_HALF_UP` for every finding whose evidence is a Clause 1.3 recomputation or comparison (ARITH-TOTAL, NUM-WORDS, DERIVATION, BOQ-QTY-LENGTH); other findings carry null. Additive, contract 2.2.0. | Clause 1.3 requires the rounding stage to be declared in the evidence, and a reason-code string is not evidence an officer can read in the letter. |
| D-57 | **`route-b/templateSheets.ts` is kept (closes P1-16).** It is not leftover template copy: it holds the artwork and span geometry that `TemplateSheet` renders on the live workbench, bound to the API by P4-08, and its spans carry no product text. Deleting it would delete the workbench rendering. | P1-16 was written before P4-08 chose the template geometry as the workbench layout; the item's own goal (no template data shown as results) is met, so the file stays. |
| D-56 | **The certificate carries the page-class record (U-1-04).** `CoverageResponse` gains `pages` (one row per page class: processed, unreadable, not requested) and `unassessed_pages` (each page with its class and the reason it was not read). Additive and optional, contract 2.1.0. | The certificate could say which pages were not read but not what kind of page they were, so a scanned block and a broken font were indistinguishable in the record. |
| D-55 | **OS-level network isolation for non-Python workers (U-10).** The Python socket guard stays, but conversion and OCR workers run with networking disabled at the operating-system level (separate container or equivalent) and a test proves it. | The Python socket guard cannot cover LibreOffice, Tesseract or any other external binary. |
| D-59 | **No silent candidate drops (13 Dec).** A candidate the Skeptic cannot turn into a finding (one reading, or a cited claim not in the ledger) is returned as Unchallenged and written to `skeptic-abstentions.json` with its reason, and the coverage record shows it. A compliance candidate with no bid date becomes an abstention. | AGENTS 2.6; P10-01 found four candidates that vanished with no record. |
| D-60 | **Bid date is an officer input (13 Dec).** `roadster run --bid-date YYYY-MM-DD` supplies it. The system never estimates it. Without it, the shoulder-width and edition checks abstain and say so. The intake and API input is the parallel session's work and is not in this change. | No entry point set a bid date, so the bid-dependent checks never ran in a real run. |
| D-61 | **Performance work keeps every output identical (13 Dec).** The extract step is 89% of a run and its cold PDF read is one single-process job. It is made parallel by page chunk, its repeated reads and parses are removed, and its quadratic scans are replaced by indexes (P11). A page artifact now stores the page before cross-page table stitching, and the reader stitches once on the assembled document, so chunk size and worker count can never change a table. `PAGE_ARTIFACT_VERSION` and `EXTRACT_VERSION` are bumped, which invalidates old caches by design. No extractor is swapped (pdfplumber stays), so no value, anchor or claim id changes. | Owner asked for a faster pipeline without reducing efficiency (accuracy). Equal output is the only safe definition of that. |
| D-62 | **Structure-list checks use two heuristics and lineage from names (13 Dec).** STRUCT-MISSING flags a structure only when the other document lists at least 3 structures of its type (MIN_LIST) and nothing of any type lies within 100 m (NEAR_M); a structure within 100 m is abstained. Revision series are inferred from file names only (an explicit `rev`/`revision`/`v`/`r` marker, same type and marker-free name, distinct markers). SPAN-LIMIT and CLEARANCE-LIMIT record abstentions because no provision or claim source exists. All three rules are capped at MINOR by the severity policy. | No source gives a tolerance or a list size; both are reversible heuristics, so they are named constants in `roadster/engines/structures/engine.py`, the cap keeps them from raising severity, and abstaining on near misses avoids a false "missing". |
| D-63 | **Borderless tables are read as an inferred grid, behind a guard (13 Dec).** On a page where the ruled reader finds no table, words that line up in columns are read with pdfplumber's text strategy, then kept only if: at least three lines split into three or more word groups (gap of 12 pt), at least 3 rows and 3 columns, 80% of rows filled across, median cell length 40 or less, and no column edge falls between two almost-touching characters. Empty separator rows are dropped and the outer cells are widened to the words that touch them. The table is marked `inferred`; its claims carry confidence 0.6 (INFERRED_GRID), so a finding on one reads at level LOW. The stored page artifact is version 4. | The ruled reader read 0 of 20 cells of a borderless page. Text alignment recovers it but also reads cover pages, contents pages and letter-spaced titles as tables, so each guard exists for a measured false table. Thresholds are named constants in `roadster/extract/pdf.py`; the marking keeps an inferred table from supporting more than a LOW finding. |
| D-64 | **Dashboard additions are built to a written contract by sub-agents in worktrees, and integrated by the executor (13 Dec).** `docs/DASHBOARD-CONTRACT.md` is the brief; API contract 2.3.0 adds `/overview` and `/abstentions`. Each package works in its own git worktree on a copy; none edits the working tree of the repo. The executor reviews each diff, copies it in, and runs every check. | The owner asked for the work to be done by Haiku 5.5 sub-agents at medium effort, to real values only. AGENTS §3 allows sub-agents read-only audits; the worktree keeps that line (the repo is not edited by them) while giving the owner what was asked. Recorded as an owner-requested exception. |
| D-18 | **Stack stays.** Python 3.12 · FastAPI · Pydantic v2 · SQLite (WAL) · pdfplumber/pypdfium2 · openpyxl · python-pptx · zipfile/XML · reportlab · React 18 + Vite + TypeScript + Tailwind v4 · pnpm · Playwright. The stack already runs the real pipeline. Postgres and any GPU are roadmap only. | Existing code; time. |

---

## 4. Scope

**Must (the submission cannot be complete without them):**
1. Real upload → extract → ledger → engines → Skeptic → findings → evidence → review → export.
2. Schedule-internal arithmetic with Clause 1.3 Decimal rounding; numerals versus words; chainage parsing and order and limits.
3. Cross-document checks between schedules, report text and workbooks, basis-aware and width-definition-aware.
4. Precedence engine that applies the Clause 1.4 ladder and reports "precedence ambiguous" when the map is not unique.
5. Severity and provenance rules as in D-06.
6. Evidence-first workbench with real crops and persisted review actions.
7. Coverage certificate per rule, with unreadable pages named.
8. Honest accuracy page (D-05).
9. PDF and XLSX export with MACHINE-GENERATED marking.
10. Notice deliverables 1–5 documented (`docs/CONCEPT-NOTE.md`, `ARCHITECTURE.md`, `VALIDATION.md`, `ACCURACY.md`, `LIMITATIONS.md`, source archive).

**Should:** KMZ spacing check; PPTX identity check; workbook integrity (formula error cells); rule-card provenance panel; circuit breaker that demotes a rule on repeated "not useful" reviews; closure tracker if time.

**Could:** the remaining template sheets; an accessible print view of the letter; blind-first audit mode.

**Out (documented as roadmap, never built or claimed):** AWS or any cloud; GPU or vision models; LLM or chat; OCR of scans (flagged as INCONCLUSIVE instead); geospatial beyond KMZ spacing; automated approval; a symbol detector for drawings; Postgres.

**Cut lines (decided now, executed by the executor):**
- If the real public-document run is not working by **Fri 11 Dec 18:00**, cut PPTX identity and KMZ spacing from Should and document them as limitations.
- If the UI six-screen set is not bound by **Sat 12 Dec 18:00**, cut the remaining sheets from the UI and keep Intake, Findings, Finding detail, Coverage, Rules and Exports.
- Never cut: evidence crops, precedence, Skeptic, honest accuracy, coverage, MACHINE-GENERATED marking, Strict Mode S, and documentation.

---

## 5. Target architecture (as built, local)

```
Officer (browser)
  └─ React workbench (Vite, TS, Tailwind v4; pages built from docs/HTML Template.html)
       └─ FastAPI (localhost only)
            ├─ workspace store (SQLite WAL, content-hash cache, resumable jobs)
            ├─ pipeline: ingest(sha256, type confirmation) → extract(pdf, xlsx, kmz, pptx)
            │            → ledger(claims, chainage spine, headers, span grammar, empty states)
            │            → engines(arithmetic, numerals-words, chainage, cross-doc, workbook,
            │                      identity, kmz, rule cards)  → candidates
            │            → Skeptic(7 tests, provenance, severity from policy/severity.yaml)
            │            → findings
            ├─ evidence (pypdfium2 crops, workbook cells)
            ├─ review store (confirm, not useful + reason, resolved, follow-up, remarks)
            ├─ metrics (officer-verified precision, coverage, runtime; no seed data)
            └─ exports (reportlab PDF, openpyxl XLSX; MACHINE-GENERATED marking)
Registry: registry/precedence.yaml, registry/rulecards/*.yaml, registry/provisions/*.yaml (provenance A/B/C, source, page, date)
Policy: policy/severity.yaml (keyed on rule IDs)
Data: the uploaded package (private to the machine), data/public/ (public NHAI and MoRTH documents fetched by script, checksummed)
```

Auto-discovery of engines and extractors stays, because it is already built and tested. The sample-specific names (D-codes) are removed.

The forward design (page map, page-level cache, extractors by page class, link layer, coverage certificate) is in `docs/ARCHITECTURE-TARGET.md` (D-46). It is not this section: this section describes what runs today.

---

## 6. Human gates (H), with defaults

The executor does not decide these. It records the default, proceeds with the default where it is safe, and waits where it is not.

| ID | Question for H | Default if no answer | Blocks |
|---|---|---|---|
| H-01 | Written evidence of the deadline extension (Notice says 7 Dec; owner says 14 Dec). | Work to 14 Dec 11:00 IST; flag the risk in the submission. | Upload date only |
| H-02 | Agent access to the sample. | Blind (D-16). | Real-document tuning by agent |
| H-03 | Repository visibility. Public needs your written approval and a scan. | Keep private until release. | Publishing |
| H-04 | Vercel production alias serving synthetic data. | Remove the alias (or the project) and stop serving synthetic data. Needs dashboard access from H. | Public exposure |
| H-05 | Confirm the move of sample folders out of the repo (D-17). | Move, path-only, now. | Sample hygiene |
| H-06 | Confirm the UI source (D-10) and that reference images in `ui/src/assets/` are not product assets (C-10). | Yes to both; reference images moved out of the repo. | UI assets |
| H-07 | Licensed IRC text or expert sign-off for the rule cards. | Provenance C (ADVISORY only). | Major/Critical from rule cards |
| H-08 | Sample run and triage on your machine (`make sample-run`, confirm or not-useful each finding, send back structure-only summary). | Not done; accuracy shows "officer-verified: none yet". | Accuracy on the real sample |
| H-09 | Demo recording and portal upload. | Executor prepares the script and the archive; H records and uploads. | Submission |
| H-10 | Submission format from the organisers. | Zip of source plus PDFs plus README. | Packaging format |

---

## 7. Phases and dates (IST)

| Phase | Window | Exit |
|---|---|---|
| P0 Governance and safety | Tue 8 Dec (today) | Charter, plan and TODO written; sample out of repo; history checked; source docs committed |
| P1 Clean slate | Tue 8 Dec evening – Wed 9 Dec | Synthetic, mock, orchestration and junk removed; worktrees and branches archived and pruned; `make verify-fast` green |
| P2 Real pipeline core | Wed 9 Dec – Thu 10 Dec | Mode, typing, KMZ and PPTX wiring, confidence, registry in the Skeptic, severity by rule ID, no synthetic code |
| P3 Real-document validation | Thu 10 Dec – Fri 11 Dec | Public documents run end to end; engines pass known-answer tests; rule cards sourced or left at C; `STATUS.md` regenerated |
| P4 Workbench on real data | Fri 11 Dec – Sat 12 Dec | Six core screens bound to the real API; no template copy; Playwright path passes |
| P5 Honest assurance and exports | Sat 12 Dec | Accuracy from reviews; coverage certificate; PDF and XLSX exports verified |
| P6 Documentation | Sat 12 Dec – Sun 13 Dec | Single doc set (D-12); Notice deliverables mapped to files |
| P7 Verification and packaging | Sun 13 Dec | Code freeze 18:00; fresh-clone test; history and text scans clean; source archive rebuilt |
| P8 Human steps | Sun 13 Dec – Mon 14 Dec 08:30 | H-08, H-09 done; upload before 08:30 target; hard stop 11:00 |

---

## 8. Risks

| Risk | Early signal | Response |
|---|---|---|
| Real DPR layouts differ from what the extractor expects | Public run shows many UNREADABLE or abstain claims | Fix generic layout handling; never add sample-specific rules; record the limit |
| Scope too large for the time | A phase exit missed by a day | Apply the cut lines in §4 |
| Sample leaks through a commit or a path | Scan hit | Stop, remove from history if committed, rotate nothing (no keys exist), record in DECISIONS |
| Agent drifts again across compaction | A session starts without reading PLAN and TODO | `AGENTS.md` makes the first action a read of PLAN.md and TODO.md |
| Deadline is actually 7 Dec | H-01 answer | Stop and advise on a late route before any other work |

---

## 9. Definition of done for the whole project

- Every TODO item is `[x] COMPLETED` with its evidence line, or it is moved to the Out list in §4 by a logged decision.
- `make verify` is green on a fresh clone. The public-document run is recorded in `docs/STATUS.md`.
- A scan of the working tree and of git history finds no sample path and no sample-derived text.
- The submission archive contains only the files in §4 "Must" plus the docs in D-12.

---

## 10. Change log

| Date | Change | By |
|---|---|---|
| 8 Dec 2026 | Plan v2.0 written from the review. Multi-agent apparatus retired (D-01). AWS removed (D-02). Synthetic product data removed (D-03). | Executor for H |
| 12 Dec 2026 | Owner's upgraded architecture stored as `docs/ARCHITECTURE-TARGET.md` (target, not as-built); decisions D-46…D-55 recorded from its U-1…U-10; P9 added to `TODO.md` with the phased acceptance checks. | Executor for H |
| 13 Dec 2026 | Owner's six-phase brief added as P10 in `TODO.md` (items P10-01…P10-12). D-59: a candidate the Skeptic cannot challenge is recorded as an abstention with its reason, never dropped (AGENTS 2.6). D-60: the officer supplies the bid date (`roadster run --bid-date YYYY-MM-DD`); the system never estimates it, and bid-dependent checks abstain without it. Root cause of the four zero-finding candidates of the public NH206 run: no bid date reached any run, so the shoulder-width check emitted DATE_UNKNOWN candidates that the Skeptic then dropped silently. | Owner brief; reason: P10-01 evidence. The API and intake bid-date input belongs to the parallel session and is not changed here. |
| 13 Dec 2026 | P11 added (P11-01…P11-07) and D-61: make the extract step faster without changing any output. | Owner request: the extract step takes most of the run time; reduce its time complexity and that of the pipeline without reducing accuracy. |
| 13 Dec 2026 | P11-09…P11-12 added: spreadsheet read made linear, intake hashing and page counts concurrent, decoded pages kept for assembly; D-61 applies unchanged (every output identical). | Owner asked whether non-PDF formats and gigabyte packages were also faster; only PDF had been. |
| 13 Dec 2026 | P10-02, P10-07, P10-08 and P10-10 closed; P10-09 stays open (needs independent labels). D-62: structure-list heuristics and name-based revision lineage. | Owner asked for accuracy and demonstration work across the open P10 items. |
| 13 Dec 2026 | P10-13 added and closed: borderless tables read as an inferred grid behind a guard (D-63); page artifact version 3 to 4. | Owner asked to make the borderless table readable; it was the one measured layout miss. |
| 13 Dec 2026 | P12 added: dashboard additions (overview strip, abstentions panel, matrix with findings, read-method badge); contract 2.3.0 (D-64). | Owner asked to show findings in a DPR more in the dashboard. |
| 13 Dec 2026 | P12-07 added: finding-page consistency pass (12 UI inconsistencies the owner showed). Read-method badge no longer claims a known position when the page region is empty. | Owner asked to fix them. |
| 13 Dec 2026 | P4-25 uses a cached run summary for Workbench and adds slide and placemark coverage units to the API contract. The full chainage spine remains available to its other callers. | Fix the reported Workbench failure when reopening a completed package. |
| 13 Dec 2026 | P4-26 keeps Intake mounted after the first visit until the browser reloads the page. Its progress continues while other pages are open, and returning to Intake restores the current step. | Preserve the officer's place through app navigation. |
| 13 Dec 2026 | P10-14 aligns unit coverage with the rule's inputs, preserves source units alongside normalized values, treats row serials as document-local, and groups drift and precedence when the exact claims and verdict agree. | The public workbook exposed misleading coverage and repeated review items. |
| 13 Dec 2026 | P10-15 requires accepted structure matches and known measurement context for drift, precedence and unit checks. Both MAJOR and CRITICAL require two independent reads of every material value at its original source location. A second local parser reads eligible native PDF evidence regions where confirmation is needed. | The engine audit found paths around the matcher and the D-06 severity gate. |
| 13 Dec 2026 | P12-08 counts unread pages by document, handles an older API without the overview route, and excludes saved cross-document row-number comparisons from review. | The Workbench showed inconsistent totals and legacy comparisons. |
| 13 Dec 2026 | P10-16 connects printed references and declared KMZ alignments to normal intake, compares explicit station correspondences, distinguishes width definitions, and reads labelled vertical clearances. | An unresolved reference stays in Coverage. A station equation applies at its stated point. Alignment comparison needs a single declared design line and explicit project design limits. Span and clearance limits still need an approved governing source. |
| 14 Dec 2026 | P10-17 moves Matrix row selection to the backend structure matcher (contract 2.4.0). An eligible row needs two usable identifiers from structure code, type and normalized chainage. Accepted matches share a row, unresolved matches show their reason separately, and findings link through the claims they cite. | An unreadable document-local row appeared as a structure at chainage zero. |
| 14 Dec 2026 | P10-18 adds a one-page landscape review dashboard (contract 2.5.0). All findings contribute to the counts by severity, verdict, family and review status. The dashboard shows saved coverage, with up to three open or follow-up findings ordered by severity and then follow-up status. The detailed letter splits overlong evidence rows, and the workbook stores source strings as text. | The officer asked for a short visual export. Auditing the existing downloads exposed a letter pagination failure and spreadsheet source strings being interpreted as formulas. |
| 14 Dec 2026 | P10-19 embeds Source Serif 4 and Figtree in the review dashboard PDF. Both fonts and their licenses ship with Roadster for offline export. | The owner specified Source Serif 4 for headings and Figtree for body text. |
| 14 Dec 2026 | P10-20 uses the regular weight of Source Serif 4 across the review dashboard headings. | The owner requested regular serif headings. |

