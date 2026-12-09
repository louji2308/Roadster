Superseded by PLAN.md and TODO.md (8 Dec 2026); kept for reference.

# IMPLEMENTATION_PLAN.md - Roadster v2 (NHAI Hackathon 8.0)

> v1.0 · 5 Dec 2026 · owner: Orchestrator. Defines **what** we build, in which phases, by which lanes, against which contracts. **How** agents behave is in `AGENTS.md`. Per-phase detail is refined by O into `orchestration/plans/P<N>.plan.md` — that file overrides this one for its phase.
> Deadline: **Mon 7 Dec 2026, 11:00 IST**. ≈ 37 h remain at time of writing (assumes P0 starts ≈ 22:00 IST, 5 Dec; O re-baselines).

## 0. How to use this file
- **O:** read fully before every phase; copy the phase section into the phase plan, adjust to the actual roster and clock, log deviations.
- **W/V:** do not read end-to-end. Use `tools/orch.sh plan --lane <ID>`; read §5 (ownership) and §6 (contracts) for what you touch.
- Anything labelled **(I)** is our inference/assumption; **(H)** needs the human.

## 1. Scoring strategy — what every phase must buy

| Criterion (marks) | What judges must *see* | Proof we ship | Built in |
|---|---|---|---|
| **Innovation (30)** | Contract precedence ladder (Clause 1.4) + Clause 1.3 arithmetic; edition-aware resolver with **AUTHORITY CONFLICT**; Skeptic "survived 7 of 7"; assurance harness | Demo Acts 1–3 (§14); Clause-1.4 ladder visual; Skeptic chips; accuracy card | P2, P3 |
| **Feasibility (30)** | Works end-to-end, CPU-only, one command; real-sample run with ≥ 1 recognisable finding; honest numbers incl. misses; runtime/cost recorded | `make demo`; sample-run report (numbers only); scoreboard with misses | P2, P4 |
| **Scalability & Sustainability (20)** | Plug-in rule/engine registry, dated provisions, circuit breaker, content-hash cache, resumable jobs, same containers → pilot, export keyed to project code, licence manifest | Auto-discovery code; `docs/` production path (AWS sealed zone as design); `LICENSES.csv`; export | P2–P5 |
| **Presentation & Documentation (20)** | Slush-faithful, exceptional UI; concept note, architecture, validation logic, accuracy assessment, limitations, source docs; recorded demo | UI (P1–P4), docs (P4–P5), demo video | P4, P5 |

**Strategic rule:** a differentiated idea only wins with a live real-sample run and at least one finding the judges recognise as real. Therefore the **demo path is built first** and the sample-aware engines with the highest chance of a real hit (workbook integrity, project identity, interval coverage) are prioritised over breadth.

## 2. Hackathon terms → controls

| Term (Notice) | Control |
|---|---|
| Teams bear all expenses | Local-only build; ≈ ₹0 cloud spend (DP-02) |
| Sample only for this Hackathon; not shared/published/used otherwise | Strict Mode S (AGENTS §2.1): sample outside repo, agents never read content, guard hooks, fingerprints, no training on it; source repo may be public only by explicit Human approval and after confidentiality scan; no sample-derived material or private outputs in Git; no public demo upload |
| No procurement right/preference | Disclaimer in README, docs, UI footer; no NHAI/IRC logos |
| NHAI may cancel/disqualify | Submission follows the portal format exactly; submit early (≤ T-2.5) |
| Deliverables 1–5 | §13 checklist |
| Expected characteristics (evidence links, severity, no unsupported assertions, assist-not-replace, not a chatbot) | Contracts C1/C2, policy file, evidence-locked scribe, level-2 autonomy, no chat panel |
| Sample Drive link in the Notice | The folder ID printed in the PDF may be truncated (**(I)**); if it 404s, the human fetches the sample via the registration portal |

## 3. Locked decisions (finalised before project start)

| ID | Decision | Rationale | Reversible by |
|---|---|---|---|
| **DP-01** | Build exactly Roadster v2 per `Idea.md`; no chatbot; autonomy ≤ Level 2 | Notice: not a chatbot; assist not replace | H |
| **DP-02** | **Local-only:** `make demo` / Docker Compose on a team machine. AWS sealed zone, Terraform, GPU nodes, Qwen bake-off = **documented production path, not built** | 37 h; NHAI cloud authorisation unanswered; Architecture §9 names this fallback; ₹0 | H |
| **DP-03** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 + SQLite (WAL) (Postgres = config swap, documented); `uv`; ruff/pytest/hypothesis/mypy; React 18 + Vite + TS + Tailwind v4; `pnpm`; Playwright; plain-SVG charts | Fast to build, agent-friendly, no heavy deps | O |
| **DP-04** | Extraction: pdfplumber + pypdfium2 (text, bbox, render) + Camelot lattice (or pdfplumber table finder) lattice-first; openpyxl; python-pptx; zipfile/XML for KMZ. Docling = optional extra fallback; OCR (Tesseract/PP-OCR) = optional extra, **off by default**; drawings: **V0 only** (vector text with coordinates) | Sample reported mostly digital; avoid heavy installs | O |
| **DP-05** | No LLM/VLM at runtime. Scribe is **templated** with an evidence-payload verifier. Three small CPU ML models (header classifier, calibrator, matcher) per `Idea.md` §6.6; a local-LLM adapter interface may exist but is off | Removes API-key, confidentiality and GPU risk; matches "code decides" | H |
| **DP-06** | **Strict Mode S** (AGENTS §2.1) | Hosted agents are third-party AI; Tools doc D14 | H only (`DP-06-WAIVER`) |
| **DP-07** | Public source repository by explicit Human approval; sample-derived content and private outputs remain excluded. `main` (O-only), `comms` (state), worker branches in worktrees; slice PRs; `--no-ff` merges | Parallel safety and user-selected hosting | O + H for visibility |
| **DP-08** | Contracts C1–C5 (§6) are O-owned; after P1 only additive changes | Parallel lanes need stable interfaces | O |
| **DP-09** | Enums fixed: verdicts (CONFLICT, NON_COMPLIANT, LEGITIMATE_DIFFERENCE, INCONCLUSIVE, AUTHORITY_CONFLICT, VERIFIED); severities (CRITICAL, MAJOR, MINOR, ADVISORY); severity from `policy/severity.yaml`; calibrator → confidence only | `Idea.md` §6.5 | O |
| **DP-10** | **Four rule cards:** shoulder width (+ edition timeline), design speed vs min radius (`R = V²/(127(e+f))` cross-check), max superelevation, gradient by terrain. **No threshold from memory.** Every value carries source URL/page + provenance A/B/C; C = Advisory-only; no expert sign-off → cap Major (never Critical) | `Idea.md` F4: sources disagree | H (licensed text) |
| **DP-11** | Design mapping per §7 / contract C5; fonts self-hosted (Lateral → Bowlby One or Antonio; Aeonik Pro → Inter); ribbon = flat-colour SVG with grain filter (no gradients) | `DESIGN.md` rules | O |
| **DP-12** | Clock: T-minus; freezes T-8 / T-3; cut ladder §11 | Time | O |
| **DP-13** | State protocol: `comms` branch + `tools/orch.sh` | No handover files; no log conflicts | O |
| **DP-14** | `Decimal` everywhere for quantities/chainage; round-half-up 2 dp; finding IDs = stable hash(rule, claim IDs) | Determinism, closure tracker | O |
| **DP-15** | Licences: no AGPL (no PyMuPDF), no Ultralytics; `LICENSES.csv` | `Tools` §4 | O |
| **DP-16** | Accuracy reporting: by defect family + tier, Wilson 95% intervals; train seeds 0–99, **frozen test seeds 100–199**; misses with reasons; SYNTHETIC watermark; sample never used for training/tuning | `Idea.md` §6.10 | O |
| **DP-17** | Names: package/CLI `roadster`; project code field = NHAI "unique project code"; timestamps IST; UI shows Indian digit grouping for money | — | O |
| **DP-18** | Sample-aware engines are **structure-driven and configurable** (header normaliser + column maps), not hard-coded to the sample; unmapped headers surface in a workbench panel the human resolves locally (never sent to agents) | Strict Mode S | O |

## 4. Requirements manifest (ask once, in P0)

O tries items marked *auto* itself (browser MCP / shell) and batches the **(H)** items into one `needs-human.md` message with defaults.

| ID | Item | Who | Needed by | Default if unanswered |
|---|---|---|---|---|
| RQ-01 | GitHub private remote + auth (`gh auth login` or token) | **H** | P0 start | Local git + branch pushes to a local bare repo; PR = branch + `READY` |
| RQ-02 | Roster: how many sessions, platforms, tiers (T1–T3); hardware (RAM/CPU) | **H** (+ `tools/envcheck.sh` auto) | P0 end | Assume 4 workers (2×T1/T2, 2×T2/T3) |
| RQ-03 | Sample placed at `~/roadster-private/sample/` (download via Drive/portal; folder ID may be truncated) | **H** (O tries browser download if no login needed; never previews contents) | **P1 end** | Pipeline runs on synthetic + public data only; real run slips to H's hands |
| RQ-04 | Private blocklist (`.private/blocklist.txt`: project name, NH no., section names) so the guard can reject leaks | **H** (2 min) | P1 start | Guard uses fingerprints only |
| RQ-05 | Public NHAI schedules (R18), MoRTH letters (R21, R22), MoRTH DPR RFP (R9) to `data/public/` | *auto* (`tools/fetch_public.sh`, browser MCP) | P1 start | Synthetic headers only; header classifier reports "synthetic-trained" |
| RQ-06 | Primary text for the four rule cards: public MoRTH circulars (*auto*); licensed IRC text / expert sign-off | *auto* + **H (optional)** | P2 | Provenance B/C; Major cap |
| RQ-07 | Submission format/portal rules (archive vs repo link, size limits, demo format) | **H** (O drafts the question) | P3 | Zip of source + docs + MP4 + PDFs |
| RQ-08 | Demo recording + final portal upload | **H** | P5 | — |
| RQ-09 | HF token / any API key | not needed | — | Do not request (AGENTS §9.4) |
| RQ-10 | Licence facts for dependencies; font files; library docs | *auto* | as needed | — |
| RQ-11 | Optional email to organisers: confirm local processing on team-owned machines is acceptable (draft in `Tools` internal note, edited to "team-owned machine") | **H** | P0 | Proceed local-only |

## 5. Prototype architecture, layout and ownership

**Flow:** `ingest (hash, type pages) → extract (text/tables/xlsx/kmz/pptx) → ledger (claims + chainage spine + normalised headers + span grammar + empty states) → entity match → engines (consistency, arithmetic, precedence, compliance, workbook-integrity, interval, identity, kmz, derivation, boq) → Candidates → Skeptic (7 tests) → verdict/severity/confidence → scribe (templated, payload-verified) → API → workbench`. Assurance (`synth`, `assure`) wraps the whole pipeline.

```
AGENTS.md  IMPLEMENTATION_PLAN.md  DESIGN.md  README.md  Makefile  LICENSES.csv
contracts/        C1 models+schemas, C2 protocols, C3 openapi+fixtures, C4 schemas, VERSION   (O)
policy/           severity.yaml, budgets.yaml                                                  (O)
registry/         precedence.yaml, header_synonyms.yaml, provisions/*.yaml, rulecards/*.yaml,
                  templates/*.yaml, sources.md                                      (L2B/L2C, schemas by O)
roadster/
  ingest/ extract/ render/        (L1A)      ledger/ match/          (L1B)
  synth/                           (L1C)      api/                    (L1D, extended L2D/L3C)
  registry/ engines/compliance/    (L2B)      engines/{consistency,arithmetic,precedence,boq,chainage_checks}/ (L2A)
  skeptic/ scribe/ ml/             (L2C)      engines/{workbook,interval,identity,kmz,derivation}/ (L3A)
  assure/                          (L3B)      engines/completeness/ closure/ audit/ (L3D)
  export/ circuit/                 (L3C)      cli.py                  (L4A)
ui/src/ design/ components/kit/ (L0B)  pages/ api/ components/workbench/ (L1D→L2D)  pages/{coverage,accuracy,rules,spine,demo}/ (L3C/L4C)
tools/            orch.sh wt.sh (O) · guard_sample.py scope_check.py design_lint.py envcheck.sh fetch_public.sh licence_check.py (L0A/L0B)
tests/{unit,contract,golden,e2e,verify}/   docs/{source,modules,submission}/   data/public/ (gitignored, scripted)
fixtures/synthetic/ (small, generated)     artifacts/ (small model files)   .private/ (gitignored)
requirements/{ingest,extract,ledger,synth,api,engines,skeptic,assure,export}.txt  all.txt (O)
```
**Ownership rule:** a path belongs to exactly one lane per phase (listed in the phase plan); `tools/scope_check.py` reads that table. Shared hotspots are avoided by auto-discovery (`@register_engine`, `@register_extractor`, route modules in `api/routes/`, rule cards/provisions as YAML).

## 6. Contracts (O writes in P0; versioned in `contracts/VERSION`)

**C1 Data contract** (`contracts/models.py` Pydantic → exported `contracts/schemas/*.json`)
- *Enums:* Verdict, Severity (DP-09) · Basis `EXISTING|DESIGN|UNKNOWN` · EmptyState `NIL|MISSING|UNREADABLE|NOT_SUPPLIED` · ReviewStatus `OPEN|CONFIRMED|NOT_USEFUL|RESOLVED|FOLLOW_UP` · NotUsefulReason `WRONG_VALUE_READ|LEGIT_DIFFERENCE|WRONG_GOVERNING_SOURCE|SUPERSEDED_PROVISION|DUPLICATE|OUT_OF_SCOPE|OTHER` · Provenance `A|B|C` · AuthorityLevel `STATUTE|MORTH_CIRCULAR|IRC_CODE|NHAI_CIRCULAR|PROJECT_SCHEDULE` · DocType `REPORT|SCHEDULE_A|SCHEDULE_B|SCHEDULE_C|SCHEDULE_D|TCS_SCHEDULE|DRAWING|CURVE_WORKBOOK|COST_WORKBOOK|KMZ|SLIDES|OTHER`.
- *Entities:* `Project(code, bid_date, chainage_limits_m)`, `Document(id, type, revision, sha256)`, `Anchor(doc_id, revision, page|sheet, bbox|cell, extractor, confidence)`, `Claim(id, entity_type, entity_key, attribute, literal, value:Decimal|str, unit, chainage_m, basis, anchor, derived_from[], empty_state)`, `Asset`, `Provision`, `Candidate`, `Refutation(test T1..T7, outcome CLEARED|DOWNGRADED|RECLASSIFIED|NOT_APPLICABLE, note)`, `Finding(id, rule_id, family, verdict, severity, confidence, evidence_pair[Anchor,Anchor], values, governing_source, provision_ref?, suggested_action, refutations[], model_stamp, observation_text)`, `Review(finding_id, officer, status, reason_code, remarks, ts)`, `CoverageRecord(rule_id, eligible, checked, unassessed, reviewed, unreadable_pages[])`.
- `contracts/defects.yaml`: defect families **D01–D20** and hard negatives **H01–H07** (Appendix A) with expected verdict/severity.

**C2 Module interfaces** (`contracts/protocols.py`)
`Extractor.extract(doc) -> Iterator[Claim]` + `.coverage()` · `Engine.run(ctx: RunContext) -> list[Candidate]` (ctx = read-only ledger, registry, project) · `Skeptic.challenge(candidate, ctx) -> Finding` · `Scribe.render(finding) -> str` (raises on out-of-payload tokens) · `Registry.resolve(scope, on_date) -> Resolution` (winner | AUTHORITY_CONFLICT + candidates + reasons) · decorators `@register_extractor`, `@register_engine(id, families)`.

**C3 API** (`contracts/openapi.yaml` + `contracts/fixtures/*.json`; mock server `Roadster_MOCK=1`)
`GET /api/meta` (contract version, mode `REAL|SYNTHETIC`) · `POST/GET /api/projects` · `POST /api/projects/{id}/import` (local path or synthetic seed) · `POST /api/projects/{id}/run` · `GET /api/jobs/{id}` · `GET /api/projects/{id}/findings?severity&verdict&rule&status&q` · `GET /api/findings/{id}` · `POST /api/findings/{id}/review` · `GET /api/evidence/{claim_id}/crop` (PNG, highlight) · `GET /api/evidence/{claim_id}/cells` · `GET /api/projects/{id}/coverage` · `GET /api/projects/{id}/chainage-spine` · `GET /api/projects/{id}/unmapped-headers` + `POST …/map` · `GET /api/assurance/scoreboard` · `GET /api/rules` · `POST /api/rules/{id}/restore` · `GET /api/projects/{id}/export?kind=letter|workbook`. Errors: `{code, message, detail}`. Fixtures include ≥ 25 findings across all severities/verdicts incl. AUTHORITY_CONFLICT, LEGITIMATE_DIFFERENCE, INCONCLUSIVE.

**C4 Registry & policy** (`contracts/schemas/{provision,rulecard,severity,precedence,template}.schema.json`)
Provision fields per `Idea.md` §6.3 (id, authority, edition, issue_date, window, scope, parameter, threshold, unit, citation+page, provenance, tests). `precedence.yaml` encodes Clause 1.4 ladder + issue→schedule map (A existing site facts · B proposed works · C facilities · D standards/deviations) + Clause 1.3 rounding. `severity.yaml`: per rule `base_severity`, `max_without_provenance`, tier budgets for "not useful" (**defaults (I):** Critical 5%, Major 10%, Minor 20%, min 5 reviews before demotion). Templates: descriptive observation wording with named slots.

**C5 Design contract** (`ui/src/design/`, `contracts/design.md`)
Tokens from `DESIGN.md` Quick Start; component kit API (PillNav, Button[filled|ghost], Card, Sticker, Marquee, Ribbon, SeverityBadge, VerdictBadge, EvidencePair, SkepticChips, LadderDiagram, StampBand, Watermark); **colour map (default)** — Severity: CRITICAL Ember, MAJOR Sunburst, MINOR Lavender, ADVISORY Sky Wash (black text, 1px outline). Verdict: CONFLICT Ember, NON_COMPLIANT Ember + code icon, LEGITIMATE_DIFFERENCE Lavender, INCONCLUSIVE Concrete Gray, AUTHORITY_CONFLICT Voltage Violet (white text), VERIFIED checkmark sticker (Mint Pop — decorative checkmark only). Sticker set (SVG, highway-themed): road sign, bridge, culvert, km-stone, cone, magnifier, checkmark, scales (precedence), "FOR OFFICER REVIEW" stamp; fills cycle across the six brand colours. Banned CSS list = `design_lint.py`.

**Change control:** `CONTRACT-REQ` → O decides ≤ 15 min → version bump → `ANSWER`. After P1, additive only.

## 7. UI plan (exceptional, on-brand, usable)

**Principle:** Slush sticker-collage energy on the landing and section banners; a **dense, calm, evidence-first workbench** inside the same visual language (pill nav, 1px black outlines, pastel bands, six-colour stickers as badges). Readability beats decoration in the workbench.

| Screen | Purpose / key elements | Data | Lane |
|---|---|---|---|
| **Landing** | Full-viewport `#dceeff` hero: "Roadster" in display type (200px+, lh 0.8) wrapped by flat blue SVG ribbon, stickers (road sign, bridge, scales, magnifier), black marquee ("ASSISTS OFFICERS · NEVER REPLACES · EVERY FINDING MARKED FOR OFFICER REVIEW"), filled "Open Workbench" + ghost "See Accuracy Card"; white band (3 pillars: Evidence · Precedence · Assurance); gray band (how it works + production path) | static | L1D→L4C |
| **Intake** | Choose package (synthetic seed / local path), run, per-document progress, pages typed, live coverage fill | `/import /run /jobs` | L2D |
| **Workbench** | Ranked findings queue (filters: severity, verdict, rule, document, status; search); detail pane: **evidence pair** (two cropped source regions side by side with extracted + normalised values), governing-source **Clause-1.4 ladder** visual, Skeptic chips ("survived 7 of 7" or downgrade reason), suggested action, severity/verdict stickers, descriptive wording, review actions (Confirm · Not useful + reason · Resolved · Follow-up · Remarks), keyboard (j/k/c/n), MACHINE-GENERATED band | `/findings /evidence` | L1D→L2D |
| **Authority conflict card** | Two candidate provisions side by side with edition/date/authority; why deadlock; one-click officer decision | finding detail | L2D |
| **Chainage spine** *(wow)* | Horizontal chainage axis; lanes per document; structures plotted; disagreements highlighted; basis toggle (existing/design) | `/chainage-spine` | L3C |
| **Coverage certificate** | Per rule eligible / checked / unassessed / reviewed; named unreadable pages; stamp-style header | `/coverage` | L3C |
| **Accuracy card** | Recall/precision by family with Wilson interval bars, calibration plot, abstention rate, **misses with reasons**, residual estimate with caveat, SYNTHETIC watermark | `/assurance/scoreboard` | L3C |
| **Rules & circuit breaker** | Rule registry (provenance, edition, owner), rolling not-useful rate vs budget, demotion log, restore | `/rules` | L3C |
| **Unmapped headers** | Human maps header → canonical field; saved to `.private/header_overrides.yaml` | `/unmapped-headers` | L3C |
| **Export** | Observation letter (.docx) + workbook (.xlsx), every machine line marked for officer review | `/export` | L3C |
| **Demo mode `/demo`** | Keyboard-driven "Three Acts" overlay following §14, works on synthetic data (watermarked) and on a real-run DB | all | L4C |

**UI acceptance checklist (V uses):** `design_lint` green · fonts local · no gradients/shadows · radii ≥ 16 (cards) / pill (controls) · body ≥ 14px · contrast OK on pastel · loading/empty/error states · responsive ≥ 1280 primary, usable at 1024 · MACHINE-GENERATED band and SYNTHETIC watermark present.

## 8. Timeline (T-minus to 7 Dec 11:00 IST)

Nominal IST clock assumes P0 starts ≈ 22:00 on 5 Dec (T-37). O re-baselines at P0 start and records actual times.

| Phase | Window | ≈ IST | Workers | Gate |
|---|---|---|---|---|
| **P0** Bootstrap & contracts | T-37 → T-35 | 5 Dec 22:00 → 6 Dec 00:00 | 2 | G0 |
| **P1** Foundations | T-35 → T-29 | → 06:00 | 4 | G1 |
| **P2** Engines + workbench core | T-29 → T-21 | → 14:00 | 4 | G2 |
| **P3** Sample-aware engines, assurance, pages | T-21 → T-14 | → 21:00 | 4 | G3 |
| **P4** Integration, real run, polish | T-14 → T-8 | → 7 Dec 03:00 | 3–4 | G4 (**feature freeze**) |
| **P5** Packaging & submission | T-8 → T-3 | → 08:00 | 3 | G5 (**code freeze T-3**) |
| Buffer / upload | T-3 → T-0 | 08:00 → 11:00 | — | submit ≤ T-2.5 |

Verification and next-phase planning overlap the tail of every phase (AGENTS §6.3). Human touchpoints: P0 (ask batch) · P1 end (place sample, run `make sample-recon`) · P4 start (first real run, triage clicks) · P5 (record demo, upload).

## 9. Phases and lanes

Format: **lane | min tier | owns | MUST / SHOULD / COULD | acceptance | worker decides**. O may re-cut lanes at phase start to match the roster; the contract boundaries do not change. The highest-numbered lane of each phase is the **SWEEPER** (also takes unclaimed lanes after the claim window + the Residual Backlog).

### P0 — Bootstrap & contracts (T-37 → T-35)
**Goal:** every later worker can start in < 5 min, unblocked, against frozen contracts.
**O does (no workers needed for these):** create repo, `main` + `comms` branches, `.gitattributes` (`merge=union` on logs), `tools/orch.sh` v0 + `tools/wt.sh` v0 (so claims/state work from minute 30); place `docs/source/` (the Notice PDF, `Idea.md`, `Tools___technologies.md`, **`Architecture.public.md` = Architecture with §8 and Internal Team Notes removed**; the full private version stays in `~/roadster-private/`), `DESIGN.md`; write contracts C1–C5 + fixtures + `policy/` + `registry/precedence.yaml`; `orchestration/decisions.md` seeded with DP-01…DP-18; roster; the single needs-human batch (RQ list); `P1.plan.md`.

| Lane | Tier | Owns | MUST | SHOULD |
|---|---|---|---|---|
| **L0A Tooling & scaffold** | T2 | `tools/**` (except orch/wt), `Makefile`, `pyproject.toml`, `requirements/**`, `.gitignore`, `docker/**`, pointer files (`.github/copilot-instructions.md`, `CLAUDE.md` → "read AGENTS.md") | `guard_sample.py` + git hooks (block sample paths, binaries > 5 MB outside fixtures, blocklist and shingle-fingerprint hits from `.private/`), `scope_check.py`, `envcheck.sh`, `fetch_public.sh` (R18 schedules, R21/R22 MoRTH letters, R9 RFP → `data/public/` + checksums), `licence_check.py`, Makefile (`bootstrap dev test lint verify verify-fast verify-lane verify-phase contract-check e2e demo assure sample-recon sample-run sample-summary sample-export`), FastAPI hello + pytest hello, `roadster` CLI stub | Dockerfile + compose; `make demo` skeleton |
| **L0B UI scaffold & tokens** | T2/T3 | `ui/**` (scaffold, `design/`, `components/kit/`), `tools/design_lint.py` | Vite+React+TS+Tailwind v4; `tokens.css` from `DESIGN.md`; self-hosted fonts via `@fontsource`; `design_lint.py` (bans per AGENTS §11 + palette check); kit v0 (PillNav, Button, Card, Sticker set ≥ 6, Marquee, Ribbon SVG with grain filter, Severity/VerdictBadge, StampBand, Watermark); `/kit` route showing everything | Kit screenshot script |

**Acceptance:** fresh clone → `make bootstrap && make verify` green · `orch.sh claim` from two shells gives different lanes, third gets `NO WORK — STOP` · guard blocks a dummy `sample/x.pdf` and a fingerprint hit · `pnpm build` ok · `design_lint` fails on a seeded gradient/box-shadow.
**Gate G0:** the above + contracts validate (`make contract-check`) + roster known + P1 plan pushed.
**Worker decides:** hook implementation details, Makefile internals, component internals, ribbon/sticker artwork.

### P1 — Foundations (T-35 → T-29) — 4 lanes
**Goal:** extract → ledger → API/UI skeleton all run on a synthetic package; synthetic ground truth exists.

| Lane | Tier | Owns | MUST | SHOULD / COULD | Acceptance |
|---|---|---|---|---|---|
| **L1A Extraction & ingest** | T2 | `roadster/{ingest,extract,render}/**`, `tools/recon.py` | Ingest router (sha256, doc typing, page typing text/raster/drawing); PDF text with char/word bbox; **lattice-first** table extraction → cells with row/col/span/bbox; XLSX (values, formulas, cached values, error cells); KMZ placemarks; PPTX slide text; per-doc/page `CoverageRecord`; crop renderer (pypdfium2 + highlight) + XLSX neighbourhood snippet; **`recon.py` = structure-only inventory** (pages, text-layer y/n, ruled-table count, sheets, formula/error counts) | S: Docling fallback behind extra; second-read hook (alt extractor); content-hash cache · C: V0 vector-callout extraction on drawing pages | Synthetic package: table cell recall ≥ 0.98 vs manifest; runs on public NHAI schedules without crash + coverage; crop PNG correct; `recon` prints no content |
| **L1B Ledger & normalisation** | **T1** | `roadster/{ledger,match}/**` | ORM + repo for C1; **chainage parser** (`12+480`, `12.480`, `Km 12/480`, `12/480`, `Ch. 12+480.500`, ranges with `to`/`–`) → Decimal metres; existing↔design map incl. station equations (from Schedule A Annex-I table) + basis tagging; **header normaliser v0** (synonym table + char-n-gram scorer, abstain below threshold, `unmapped` list, overrides file); **span-arrangement grammar** (`N x L`, `N span(s) of L m`, `1 span with 12 m span length`, multi-term, footnote asterisks) → derived claims keeping operands; four empty states; table→claims builder; rule-based entity matcher | S: units normaliser · C: hook for L2C header classifier, Splink matcher | ≥ 40 table-driven parser cases; hypothesis round-trip; synthetic Schedule B → claims ≥ 0.99 correct; no `float` in module |
| **L1C Synthetic package & seeded defects** | T2 | `roadster/synth/**`, `fixtures/synthetic/**` | Project-truth model → renderers: Schedules A–D PDFs (ruled tables, header variants, NIL tables, existing vs design chainage), TCS interval table, report chapter PDFs, BOQ/cost XLSX (formulas; optional error cell), curve workbook XLSX, KMZ, PPTX; **injector for ≥ 12 of D01–D20 + hard negatives H01–H07**; manifest with doc/page/cell anchors; deterministic seeds; train/test split per DP-16; `roadster synth` CLI | S: metamorphic transforms (format rewrite, km↔m, reorder, station-equation rebase, header-synonym swap) · C: drawing-lite PDFs with vector callouts | Same seed → identical manifest + values; manifest schema-valid; anchors verified by reading back with pdfplumber/openpyxl |
| **L1D API & workbench shell** | T2 | `roadster/api/**`, `ui/src/{pages,api,components/workbench}/**` | FastAPI per C3 (mock mode from fixtures; DB-backed stubs same shapes); job table; TS client generated from OpenAPI; **landing page full Slush treatment**; app shell; findings queue + detail skeleton with fixture crops; review actions; `/api/meta` banner | S: intake page skeleton; ≥ 25 realistic fixtures · C: demo route stub | `make dev` works; Playwright smoke: landing → workbench → open finding → "Not useful" persists; `design_lint` + `contract-check` green |

**Gate G1:** `make e2e-extract` (synthetic package → ledger counts match manifest) · UI mock workbench usable · API == OpenAPI · all PRs `VERIFIED`. **Human:** sample placed, `make sample-recon` run, numbers-only summary pasted to O.
**Finalised at phase start (O):** DB table names (C1), crop endpoint contract, manifest schema, header canonical field list. **Worker decides:** Camelot vs pdfplumber tables, parser grammar implementation, renderer library (reportlab/openpyxl), React state lib.

### P2 — Engines + workbench core (T-29 → T-21) — 4 lanes
**Goal:** on a synthetic seed the real pipeline produces findings, shown with real evidence in the workbench.

| Lane | Tier | Owns | MUST | SHOULD / COULD | Acceptance |
|---|---|---|---|---|---|
| **L2A Cross-document, precedence, arithmetic** | **T1** | `roadster/engines/{consistency,arithmetic,precedence,boq,chainage_checks}/**` | Entity-attribute comparison across documents on the spine (count mismatch, missing/extra structure, attribute drift, **basis-aware**, width-definition-aware); **precedence engine** from `precedence.yaml` (governing source, "precedence ambiguous", "no contractual precedence", prediction flag); numerals-vs-words; **Clause 1.3 Decimal recompute** (sums, N×L, totals; rounding stage declared); chainage checks (transposition, outside limits, non-monotonic); BOQ duplicate/unit/qty-vs-length with subtotal awareness. Emit Candidates only | S: peer-quantity outlier (Advisory) | Detection tests per family (D01–D09, D12–D14) on train seeds; **hard negatives H01–H04 silent**; precedence table tests mirror `Idea.md` §6.2 row by row |
| **L2B Registry, resolver, rule cards** | **T1** | `roadster/registry/**`, `registry/{provisions,rulecards,sources.md}`, `roadster/engines/compliance/**` | Provision loader/validator; **resolution order 1–6** with AUTHORITY_CONFLICT; edition-citation extraction + inconsistency (D10); applicability by bid/DPR date; Schedule D deviation layer first; **four rule cards** (DP-10) evaluated against schedule/curve-workbook claims; BM25 mapping of free-text citations → registry IDs; values sourced via browser from public primary docs, each with URL/page/date; unsourced = provenance C | S: AUTHORITY_CONFLICT end-to-end fixture (two editions) · C: resolver explanation payload | ≥ 25 table tests incl. every step + deadlock; schema test: no card without source + provenance; worked shoulder-width example yields both "compliant under X / non-compliant under Y" and AUTHORITY_CONFLICT |
| **L2C Skeptic, calibration, scribe, ML** | **T1** | `roadster/{skeptic,scribe,ml}/**`, `registry/templates/**`, `artifacts/**` | **Seven refutation tests** (basis, revision, definition, read, provision, subtotal, rounding) each unit-tested; verdict assignment; severity from policy; **Critical gate**; stable finding ID; evidence verifier + **templated scribe** (descriptive; rejects out-of-payload tokens); header classifier (char-n-gram + linear; leave-one-project-out on public schedules); confidence calibrator (LR + isotonic on train seeds + hard negatives); `ml/metrics.py` (Brier, ECE, reliability bins) shared with L3B; fallbacks if artifacts missing | C: Splink/Fellegi–Sunter matcher | Each test has pos/neg cases; property test: scribe output tokens ⊆ payload; Critical gating tests; ECE computed on held-out train-split |
| **L2D Workbench core UI** | T2 | `ui/src/pages/{workbench,intake}/**`, `ui/src/components/evidence/**`, `roadster/api/routes/{findings,evidence,review}.py` | Real-data wiring; evidence pair with extracted + normalised values; Clause-1.4 ladder visual; Skeptic chips; suggested action; review actions + reason codes; MACHINE-GENERATED band; intake with live progress; keyboard nav; empty/loading/error states | S: AUTHORITY_CONFLICT split card, INCONCLUSIVE "officer must resolve" panel, LEGITIMATE_DIFFERENCE explanation | Playwright flows on real synthetic run; `design_lint`; V screenshot review |

**Gate G2 (Tier A core):** `make e2e` on a synthetic seed → findings in workbench with real crops; ≥ 8 defect families detected; hard negatives silent; scribe verifier passes; review state persists.
**Finalised at phase start (O):** `Candidate`→`Finding` field mapping, policy numbers, merge order (L2B,L2A → L2C → L2D). **Worker decides:** matching tolerances, regexes, model hyper-parameters, component composition. L2C codes against Candidate fixtures until L2A/L2B merge.

### P3 — Sample-aware engines, assurance, product pages (T-21 → T-14) — 4 lanes
| Lane | Tier | Owns | MUST | SHOULD / COULD | Acceptance |
|---|---|---|---|---|---|
| **L3A Sample-aware engines** | **T1** | `roadster/engines/{workbook,interval,identity,kmz,derivation}/**` | **Workbook integrity** (formula graph, `#REF!/#DIV/0!` cells, cached vs recomputed, hard-coded override in formula column, Clause 1.3 rounding); **project identity** consensus + outliers across all docs incl. slides (stray title, empty slide); **interval coverage** (TCS gaps/overlaps/limits/IDs); **KMZ chainage spacing** (geodesic vs chainage Δ; Advisory unless large); **derivation chain** across traffic/pavement/DPR; curve-workbook ingest feeding rule cards. Structure-driven via header normaliser (DP-18) | S: sandboxed LibreOffice recalc (macros off) with pure-Python fallback | Synthetic fixtures for D15–D20 detected; hard negatives silent; engines run with zero code changes when column names differ (override file) |
| **L3B Assurance engine** | **T1** | `roadster/assure/**`, `roadster/api/routes/assurance.py`, `roadster/cli.py` (`assure`) | Scoreboard runner over frozen test seeds; recall/precision by family + tier with **Wilson 95%**; abstention + runtime; **misses with reasons**; calibration metrics; **coverage certificate** generator; metamorphic test runner; frozen-split enforcement (ML refuses sample paths) | S: **Chapman residual estimate** with caveat · C: blind-first overlap data model | `make assure` emits scoreboard JSON + coverage JSON; metamorphic tests pass; ≥ 1 miss reported honestly with reason |
| **L3C Product pages & exports** | T2 | `ui/src/pages/{coverage,accuracy,rules,spine,unmapped}/**`, `roadster/{export,circuit}/**`, routes for them | Coverage certificate page; accuracy card page (SYNTHETIC watermark, interval bars, calibration plot, misses); rules + **circuit breaker** (rolling not-useful per rule, tier budgets from policy, auto-demote to Advisory, log, restore); **chainage spine visual**; unmapped-headers panel (writes `.private/` override); export letter (.docx) + workbook (.xlsx) with review marks | S: closure tracker UI | Playwright on each page; demote demo: 6 "not useful" clicks demote a rule and the queue updates; exports open and carry the mark |
| **L3D Tier B** | T2 | `roadster/engines/{completeness,closure,audit}/**` | Completeness rules from the public DPR RFP checklist (R9/R10 via browser; items cited); closure tracker (re-run diff → closed/open/new by stable IDs) | S: blind-first audit mode · C: peer-outlier if not done by L2A | Checklist cites its source; closure diff test on two synthetic runs. **First to be cut** (§11) |

**Gate G3:** `make assure` + coverage certificate + all new pages render real data; circuit-breaker demo works; exports open; sample-aware engines pass tests. **Worker decides:** plotting in plain SVG, doc generation library, formula-evaluation approach.

### P4 — Integration, real run, polish (T-14 → T-8) — 3–4 lanes; **feature freeze at T-8**
| Lane | Tier | Owns | MUST | Acceptance |
|---|---|---|---|---|
| **L4A Integration & hardening** | **T1** | `roadster/cli.py`, `tests/e2e/**`, `docker/**` | Single pipeline command; resumable jobs; content-hash cache; error→INCONCLUSIVE paths; determinism test (two runs identical); perf profile; `make sample-run` (numbers-only stdout), `sample-summary`, `sample-diagnose` (error classes + page numbers only); Playwright e2e on the demo path | Synthetic run < 3 min; determinism test green; sample commands print no content |
| **L4B Real-run support** | **T1** | tuning inside owned modules via PR | **With H:** H runs `make sample-run`, opens workbench on `.private/sample.db`, triages (confirm/not useful, header mappings); agents work only from `sample-summary`/`diagnose` numbers + synthetic reproductions; fix extraction/engine gaps; circuit breaker demotes noisy rules; goal ≥ 1 human-confirmed real finding + coverage certificate | Report: counts by verdict/severity, coverage %, runtime, per-rule not-useful rate — **no content** |
| **L4C UI polish & demo mode** | T2 | `ui/**` (polish), `ui/src/pages/demo/**` | Slush-fidelity pass (landing, stickers, marquee, bands), loading/empty/error states, `/demo` Three-Acts overlay, screenshot automation (synthetic only) | `design_lint` green; V visual review passes DESIGN checklist |
| **L4D Docs foundation** | T3 | `docs/modules/**`, `README.md`, `docs/submission/**` | README (one-command run), architecture doc (from `Architecture.public.md` + as-built deltas), validation-logic doc (from `Idea.md` §6.2–6.5), API doc | Fresh reader can run demo from README |

**Gate G4 (feature freeze):** deterministic full run; real-run report exists (or documented fallback); UI polished; all PRs merged. **Human:** real run + triage (≈ 1 h).

### P5 — Packaging & submission (T-8 → T-3) — 3 lanes
| Lane | Tier | Owns | MUST |
|---|---|---|---|
| **L5A Concept note & tech docs** | T2 | `docs/submission/**` | **Concept note** (solution, methodology, stack, intended application, "no procurement right"); **technical documentation** (architecture, validation logic, **performance/accuracy assessment from recorded runs**, limitations, further development, production path incl. AWS sealed zone as design) — all from `docs/source` minus internal notes; PDF + MD |
| **L5B Source package & compliance** | T2 | `docs/submission/**`, `LICENSES.csv`, build scripts | Licence manifest; **sanitisation scan** (guard over entire tree + archive; strips `docs/source`, `orchestration/`, internal notes, `.private`); reproducible `make demo` (README-only); source archive; `submission/` tree |
| **L5C Demo assets & sweeper** | T3 | `docs/submission/demo/**` | Demo script (§14), seeded demo DB (synthetic, watermarked), screenshots, `make sample-export` instructions for H; **Residual Backlog** |

V: **fresh-clone test** (README only, temp dir) + final confidentiality scan on the archive. **Gate G5:** archive verified → H uploads (≤ T-2.5). **Human:** record demo, run `make sample-export` into `submission/private-outputs/`, review it, upload to the portal.

## 10. Gates and verification catalogue

| Gate | Pass criteria (commands) |
|---|---|
| G0 | `make bootstrap verify contract-check`; claim-mutex test; guard demo; roster recorded |
| G1 | `make e2e-extract`; mock UI smoke; OpenAPI diff clean; `sample-recon` summary received (or logged as delayed) |
| G2 | `make e2e` (synthetic seed → findings in UI); detection tests per family; hard negatives silent; scribe property test |
| G3 | `make assure`; coverage + accuracy pages show real run data; circuit-breaker demo; exports; sample-aware engine tests |
| G4 | Determinism test; resumable-job test; `make sample-run` report (or fallback note); `design_lint` clean; feature freeze |
| G5 | Fresh-clone test; sanitisation scan clean on archive; docs ↔ Deliverables 1–5 matrix complete; licence manifest |

V also runs on **every PR**: scope · tests · contracts · independent tests · confidentiality · design · licences (AGENTS §8).

## 11. Scope ladder and cut triggers (O enforces)

| Trigger | Action |
|---|---|
| Tier A core not end-to-end on synthetic at **T-21** | Cut all Tier B (L3D); rule cards 4 → 2 (shoulder width + radius); Docling/OCR dropped |
| Assurance + coverage not working at **T-14** | Cut sample-aware engines except workbook-integrity + project-identity; cut spine visual; keep accuracy card (even from fewer families) |
| Sample not available by **T-14** | Real run becomes the human's task at P5 start; narrative uses synthetic + public-schedule runs, clearly labelled |
| Any lane > 1.5× estimate | Re-plan: split or cut its COULD/SHOULD |
| **T-8** | Feature freeze — no new features |
| **T-3** | Code freeze — packaging only; submit ≤ T-2.5 |

**Never cut:** evidence-first detail view, precedence engine, Skeptic, accuracy card with misses, coverage certificate, concept note, source + docs, MACHINE-GENERATED/SYNTHETIC labelling, Strict Mode S.

## 12. Risks (hackathon-specific)

| Risk | Early signal | Mitigation |
|---|---|---|
| No real finding on the sample | Zero confirmed findings after first full run | Prioritise workbook-integrity/identity/interval engines; prepare legitimate-difference + INCONCLUSIVE stories; coverage certificate still demonstrates value |
| Extraction fails on sample structure | Low coverage in `sample-recon`/`diagnose` | Lattice-first + fallback; header-override panel; abstain not guess |
| Strict Mode S slows debugging | Lane stuck on sample-only bug | `diagnose` error classes + synthetic repro; `HUMAN-ASK` for a redacted snippet |
| Conflicts between parallel lanes | `CONFLICT` messages rising | Auto-discovery; slice PRs; ownership table; per-lane requirements |
| Rule values wrong/unsourced | Two sources disagree | Provenance grades; C = Advisory; cap Major without sign-off; show the disagreement as AUTHORITY_CONFLICT |
| Over-build | Tier A unfinished at T-21 | §11 cuts |
| Weak agent on hard lane | Repeated BLOCKED/bounce | T-tier claim rule; O reassigns to T1/sweeper |
| UI looks generic or illegible | V visual review fails | `design_lint` + C5 kit; polish lane L4C; readability rules in §7 |
| Submission format unknown | No answer to RQ-07 | Default archive layout; confirm at P3 |
| Leak via commit/screenshot | Guard hit | Hooks, fingerprint scan, archive scan at G5 |

## 13. Submission checklist (Notice deliverables)

| # | Deliverable | Artefact | Lane |
|---|---|---|---|
| 1 | Concept note | `submission/Concept_Note.pdf/.md` | L5A |
| 2 | Working prototype demo (schedule validation + cross-document checks) | `make demo`; recorded video; live demo path | L4C, H |
| 3 | Sample outputs with source refs/evidence | (a) synthetic outputs, watermarked, in repo docs; (b) **real-sample outputs** from `make sample-export` → `submission/private-outputs/` (not in git, given to NHAI only) | L4B, H |
| 4 | Technical documentation (architecture, validation logic, performance/accuracy, limitations, further development) | `submission/Technical_Documentation.pdf/.md` + `docs/modules/` | L5A, L4D |
| 5 | Source code + technical docs | `submission/roadster-source.zip` (sanitised) + README | L5B |
| + | Licence manifest, limitations, disclaimer, demo script | `LICENSES.csv`, docs | L5B, L5C |

## 14. Demo mapping (≈ 8 min; `/demo` follows this)

1. **Stakes (45 s)** — one CAG figure and why DPR errors become change-of-scope orders (`Idea.md` §3).
2. **Drop the package (30 s)** — autonomous run → ranked observations; coverage certificate fills.
3. **Act 1 – real discrepancy (90 s)** — two anchors, normalised values, Clause 1.4 governing source, suggested action, Skeptic 7/7.
4. **Act 2 – no false alarm (60 s)** — existing vs design chainage (LEGITIMATE_DIFFERENCE) and **AUTHORITY_CONFLICT** (two editions; system declines to guess).
5. **Numerals vs words (30 s).**
6. **Act 3 – assurance (90 s)** — accuracy card by family with intervals, **a miss**, calibration, residual estimate with caveat; SYNTHETIC watermark.
7. **Officer in control (45 s)** — "not useful" clicks → rule demoted; audit trail.
8. **Close (30 s)** — production path, export keyed to project code, limitations stated.

## Appendix A — Defect families and hard negatives (`contracts/defects.yaml`)

| ID | Defect family | | ID | Hard negative (must stay silent) |
|---|---|---|---|---|
| D01 | Arithmetic/total error | | H01 | Existing vs design chainage difference explained by map/station equation |
| D02 | Numerals ≠ words | | H02 | Difference fully explained by Clause 1.3 rounding |
| D03 | Chainage transposition | | H03 | Subtotal / carried-forward line mistaken for duplicate |
| D04 | Chainage outside project limits | | H04 | Different width/length definition (deck vs carriageway; overall vs clear span) |
| D05 | Basis mixing (existing vs design) | | H05 | Older edition cited where it governed at the bid date |
| D06 | Attribute drift (span arrangement, width) | | H06 | Explicit NIL table (not missing) |
| D07 | Count mismatch | | H07 | Schedule D deviation overriding the general standard |
| D08 | Missing structure | | | |
| D09 | Extra structure | | | |
| D10 | Inconsistent edition citation | | | |
| D11 | Code-limit violation (rule cards) | | | |
| D12 | BOQ duplicate | | | |
| D13 | BOQ unit error | | | |
| D14 | BOQ quantity vs length | | | |
| D15 | Project-identity mismatch | | | |
| D16 | Sheet gap / empty slide | | | |
| D17 | Workbook error cell / hard-coded override | | | |
| D18 | TCS interval gap/overlap | | | |
| D19 | KMZ marker spacing vs chainage | | | |
| D20 | Derivation-chain mismatch | | | |

## Appendix B — Orchestrator phase-start checklist
☐ Read AGENTS §6/§9, this file's phase section + §3/§5/§6, `decisions.md`, dashboard, last verify reports, human answers · ☐ Roster → worker count (1–4) · ☐ Write `P<N>.plan.md` · ☐ Contracts/fixtures/stubs frozen + tagged · ☐ Ownership table + acceptance commands in plan · ☐ Phase-start decisions logged · ☐ Human gates + defaults in `needs-human.md` · ☐ Claim window set; sweeper marked · ☐ `PHASE-START` posted; dashboard updated · ☐ V alerted · ☐ Draft next plan as soon as the first PR is with V.
