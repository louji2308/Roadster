# Roadster â€” Architecture

Status (2026-12-08): this is a design document. The parts built on `main` are the ingest, extraction, ledger, engines, Skeptic, assurance (scoreboard and coverage), upload-and-run workspace, PDF and XLSX exports, and the workbench. Not built: calibration (confidence is raw), OCR, vision models, the GPU path, the AWS deployment, the blind-first audit, the completeness and closure engines, the residual-defect estimate and peer-outlier analysis. Measured facts are in `docs/CURRENT-STATE.md`.

Role of this file: the complete architecture, diagram, workflow, how it meets NHAI's expectations, why it is a strong entry, and its limits. Idea and rules: `Idea.md`. Tools, security and cost: `Tools & technologies.md`.

Evidence tags: [P] primary, [S] secondary, [V] vendor-run, [I] our inference. R1â€“R28 are in `Idea.md`, R29â€“R37 in `Tools & technologies.md`.

---

## 1. Architecture in one paragraph
Documents move one way through a sealed zone; only approved exports leave. Officers and the API start jobs, CPU workers and the on-demand GPU node fill the claim ledger, the deterministic engines and the Skeptic turn it into findings, and storage keeps the evidence. The sealed zone receives signed images and model weights from the build zone and nothing else, and officers reach results only through the workbench.

**Core flow:** intake and router (page type, hash, offline) â†’ extractors (native text, lattice tables, Docling fallback, OCR for scans only) â†’ claim ledger and chainage spine â†’ contract precedence engine and rule engine, fed by the provision resolver and provision memory â†’ Skeptic â†’ calibrator â†’ evidence-locked scribe â†’ officer workbench. Underneath: a deterministic orchestrator with resumable jobs, and the seeded-defect injector with its scoreboard. Everything sits inside a sealed boundary.

---

## 2. Diagram
Roadster sealed AWS architecture Â· 3 zones, 12 components

```mermaid
flowchart TD
  OFF[Officers, MFA session]
  SHOW[Showcase - synthetic data only, no route to sealed zone]
  subgraph BUILD[Build zone - internet, public items only]
    B1[Open-weight models and packages]
    B2[Train header classifier, matcher, calibrator]
    B3[Signed images and weights snapshot]
    B1 --> B3
    B2 --> B3
  end
  subgraph SEALED[Sealed zone - AWS Mumbai - no internet route]
    WB[Officer workbench]
    API[API and model gateway]
    ORCH[Orchestrator - Postgres job queue]
    CPU[CPU workers - pdfplumber, Camelot, Docling, PP-OCRv6, Tesseract, openpyxl]
    GPU[GPU node on demand - Qwen3-VL-8B, PaddleOCR-VL-1.8, Qwen4-35B-A3B candidate]
    LED[Claim ledger and chainage spine]
    REG[Provision registry and memory]
    ENG[Deterministic engines]
    SKP[Skeptic, calibrator, evidence verifier]
    STO[(S3 and PostgreSQL with KMS keys)]
    GRD[Guardrails - service policies, CloudTrail, 180-day logs, budgets]
    WB --> API --> ORCH
    ORCH --> CPU --> LED
    ORCH --> GPU --> LED
    LED --> ENG
    REG --> ENG
    ENG --> SKP --> STO
    GRD -.- STO
  end
  OFF --> WB
  B3 --> ORCH
```

Colour meaning in the original drawing: AI model runs in CPU workers, GPU node and provision memory; deterministic code in API, orchestrator, claim ledger, engines and Skeptic; the rest is infrastructure, people and data.

---

## 3. Components

| Component | What it does |
|---|---|
| Officers | Enter through an MFA session tunnel |
| Officer workbench | Source evidence side by side; verdicts, severity, review status; exports marked for officer review |
| API + model gateway | Roles, authentication, job control; one gateway for every model; logs hold hashes, never content |
| Orchestrator | Postgres job queue; jobs resume and de-duplicate by content hash; routes each page to native, OCR or vision; escalates only hard cases |
| CPU workers | pdfplumber, Camelot, Docling, XLSX; PP-OCRv6 and Tesseract (two reads); our ML: header, matcher, calibrator |
| GPU node, on demand | VLM-S Qwen3-VL-8B reads drawings; PaddleOCR-VL-1.8 for hard scans; LLM-L Qwen4-35B-A3B, if it wins the bake-off |
| Claim ledger and chainage spine | Every value kept with document, page, box or cell, extractor and confidence |
| Provision registry and memory | Editions, circulars, Schedule D; provenance grade A, B or C; BM25 and BGE-small retrieval; retrieval proposes, registry rules; parameters and page references only |
| Deterministic engines | Consistency, arithmetic, precedence; provision resolver, compliance; completeness, workbook integrity; geospatial, interval, identity; derivation chain across reports |
| Skeptic, calibration and assurance | Seven refutation tests, trained confidence score, evidence verifier; seeded-defect scoreboard and coverage certificate |
| Encrypted storage | S3 and PostgreSQL with our own KMS keys; findings, evidence, audit trail; model weights on a read-only volume |
| Guardrails and audit | Policies block AI services and regions; CloudTrail, 180-day logs, budgets; no public IP, no internet route |
| Build zone (outside) | Public items only; open-weight models; trains the three small models; sends signed images |
| Showcase (outside) | Synthetic data only; CPU-only judge demo; no route to the sealed zone |

---

## 4. End-to-end workflow
1. **Prepare (build zone).** Download models and packages, train the three small models on public and synthetic data, build signed images and weights snapshot, run the bake-off.
2. **Bring up the sealed zone** with Terraform; confirm there is no egress path; dry run on synthetic data.
3. **Intake.** An officer drops a DPR package. Each file is hashed; each page is typed.
4. **Route.** Orchestrator sends each page to native text, OCR or vision. Only hard cases escalate.
5. **Extract.** Text, tables, workbooks, KMZ and slides are read. A second read is taken where reads disagree or a value feeds a Critical or Major finding.
6. **Build claims.** Every value is stored with its source anchor; chainages converted to metres; headers normalised; span strings parsed; empty states recorded.
7. **Match entities** across documents (same physical structure).
8. **Resolve provisions** applicable to the project's bid or DPR date.
9. **Run engines:** consistency, arithmetic, precedence, compliance, completeness, sample-specific engines.
10. **Challenge** every candidate finding with the Skeptic's seven tests.
11. **Verdict, severity, confidence.** Six verdicts; severity from the policy file; calibrator (not shipped) would set confidence only. Critical needs provenance A or B, two agreeing reads and survival of every applicable test.
12. **Write the observation** from a locked evidence payload; a verifier rejects any generated number, clause or chainage not in the payload.
13. **Officer review.** Evidence first: confirm, not useful (reason code), resolved, follow-up, remarks.
14. **Learn on the checker.** Rules exceeding the "not useful" budget are demoted to Advisory, logged and reversible.
15. **Report.** Coverage certificate, accuracy card, observation letter and workbook; export keyed to the unique project code.
16. **Resubmission.** Re-run and mark each earlier observation closed, open or new.
17. **Close out.** After evaluation, destroy the sealed zone and record a destruction log.

Item 16 and the blind-first audit are not built.

---

## 5. Data contract (draft, also the proposed DPR annexure schema)

| Entity | Key fields |
|---|---|
| Project | unique project code, bid date, chainage limits |
| Document | type, revision, hash |
| Claim | entity type, attribute, literal text, canonical value, unit, chainage and basis, page and box or sheet and cell, extractor, confidence |
| Asset | type, chainage, basis |
| Provision | ID, authority level, edition, window, scope, parameter, threshold, citation, provenance grade |
| Finding | verdict, severity, confidence, evidence pair, governing source, suggested action, refutation results |
| Review | officer, status, reason code, timestamp |
| Coverage | rule, eligible, checked, unassessed |

**Model roles.** Models read ambiguous regions and draft observation wording from a locked evidence payload. Models never compute, never choose clauses and never set severity.

---

## 6. Trust design (what makes results reliable and explainable)
- Numbers are copied from source tokens, never generated.
- Every finding has an evidence pair, a governing source and a suggested action.
- The system can say "I do not know": INCONCLUSIVE, AUTHORITY CONFLICT, precedence ambiguous.
- It tries to disprove its own findings before showing them.
- Unread pages are named in the coverage certificate, not hidden.
- Descriptive wording and evidence-first screens against automation bias.
- Reruns are deterministic and cached by input, model and prompt hash.

---

## 7. Vision for drawings
Vision is used to understand drawings, in this order.

| Level | Method | Used when | Trust |
|---|---|---|---|
| V0 | Vector extraction: characters, lines, curves with coordinates | Page has a text layer (typical for CAD exports) [I] | High |
| V1 | Render at 300 DPI, tile with overlap, PP-OCRv6 + Tesseract | Outlined text or raster sheets | Medium; two reads must agree for Critical |
| V2 | VLM-S gets the crop, V0/V1 tokens and a JSON schema; associates callouts with elements, reads legends and sheet titles, classifies sheet type and chainage range | Meaning unclear from tokens alone | Medium; numeric-provenance rule applies |
| V3 | LLM-L on unresolved items only | V2 cannot decide | Medium; same rule |
| V4 | Geometry measured from vector lines, for plausibility | Advisory only | Low; never governing, because the contract ranks a written dimension above a scaled one [R16] |

Sample mapping: typical cross-sections give element widths and slopes to compare with the TCS schedule and Schedule B; plan and profile gives stationed callouts for structures, curves and gradients to compare with the curve workbook and Schedule B; road furniture gives items and chainages to compare with Schedule C and the cost workbook. A trained symbol detector for furniture is roadmap, trained on public drawings in the build zone.

---

> Public architecture. Section 8 (sample-specific design) and the internal team notes were removed from this public copy under DP-07 and the confidentiality rules (Strict Mode S).

## 9. Deployment

| Layer | Hackathon (single sealed account) | Production path |
|---|---|---|
| CPU compute | One EC2 instance with Docker Compose: API, workers, Postgres | ECS on Fargate or EC2; workers scale on queue depth |
| GPU compute | g6.xlarge (L4) for small vision and Paddle; g6e.xlarge (L40S) for large model; on demand | Auto Scaling groups or AWS Batch scaling from zero |
| Queue and state | Postgres job table | SQS + Postgres |
| Database | PostgreSQL container | RDS Multi-AZ, encrypted |
| Object store | S3 with KMS, Block Public Access, VPC endpoint, versioning | Same + Object Lock for audit exports |
| Images | Private ECR with scanning | Same + replication from build account |
| Secrets and keys | Secrets Manager or SSM; KMS per environment | Same + rotation, split admin duties |
| Network | VPC, private subnets, gateway and interface endpoints | Multi-AZ; Mumbai primary, Hyderabad recovery |
| Access | SSM Session Manager + MFA, named users | SSO against NHAI's identity provider |
| Interface | React app served by API container; PDF.js | Same, behind internal load balancer |
| Audit | CloudTrail, flow logs, GuardDuty, CloudWatch | Organisation trail into locked bucket |
| Cost guard | Budget alerts, idle-stop, scheduler | Same + anomaly detection |
| Infrastructure as code | Terraform one-command create/destroy | Same in a landing-zone pipeline |

The sample is processed in the cloud only after NHAI's written confirmation; otherwise the identical containers run on a team-controlled machine (`Tools & technologies.md`, section 5).

### Scale path
| Stage | Shape | What changes |
|---|---|---|
| 1. Hackathon | One sealed node + on-demand GPU, Compose, Postgres queue | Nothing else needed |
| 2. Pilot | ECS, RDS, SQS, GPU auto scaling from zero, SSO, export keyed to project code | Same images and code |
| 3. NHAI-wide | Multi-account landing zone, Mumbai primary and Hyderabad recovery, or NHAI-owned or other empanelled infrastructure; shared GPU pool with batched serving | Same open-weight models, no lock-in |

Documents are processed once and hashed; rules run on a normalised ledger, so adding a DPR is cheap and adding a rule does not re-read PDFs. Pages are processed in parallel.

### Degraded modes
- **No GPU:** deterministic pipeline still runs on digital inputs; PaddleOCR-VL and Qwen disabled; drawing-only and raster-only values become INCONCLUSIVE; coverage certificate shows reduced coverage.
- **Large model unstable:** VLM-S for extraction and templated wording.
- **Weights missing or unverified:** model service refuses to start rather than load an unpinned file.

---

## 10. Fit with NHAI's expectations

### Five areas in the notice
| Area | Architecture answer |
|---|---|
| Information extraction | Native text, lattice tables, Docling, two-read OCR, workbooks, KMZ, slides, vision ladder V0â€“V4; every value anchored |
| Technical validation | Provision registry and resolver; four geometric rule cards |
| Technical schedule validation | Claim ledger, chainage spine, precedence engine, header normaliser, span grammar |
| Completeness and consistency | NHAI's DPR checklist; cross-document engines; identity, interval, derivation, workbook engines |
| Review observations | Evidence pair, governing source, suggested action, severity; letter and workbook export |

### Expected characteristics
| Characteristic | Architecture answer |
|---|---|
| Evidence-linked observation with compliance action | Document, page, box or cell, extracted value, provision citation, suggested action |
| Severity classes | Critical, Major, Minor, Advisory from editable policy |
| No unsupported assertions | Locked evidence payload and verifier; registry-only clauses |
| Assist, not replace | Autonomy ceiling at level 2; officer decides; machine lines marked for review |
| Reliability, explainability, utility over chatbot | Skeptic, coverage certificate, accuracy card; no chat panel |

### Deliverables
| Deliverable | Source in this design |
|---|---|
| 1. Concept note | `Idea.md` and `Tools & technologies.md` |
| 2. Demo of schedule validation and cross-document consistency | Built on `main`; seed-0 run measured 2026-12-08 (see `CURRENT-STATE.md`) |
| 3. Sample outputs with discrepancies and references | From the first run on the sample |
| 4. Technical documentation | This file; validation logic in `Idea.md` sections 6.2â€“6.5; accuracy method 6.10; limitations and further development below |
| 5. Source code | From the build |

---

## 11. Performance and accuracy assessment
- Seeded-defect recall and precision by family and severity tier, with intervals.
- Hard negatives that must not fire; metamorphic tests.
- Calibration: Brier score, expected calibration error, reliability plot.
- Header classifier: leave-one-project-out accuracy and abstention.
- Abstention rate, run time, cost per DPR, coverage per rule.
- Misses are listed with reasons.
- Frozen test set; real and synthetic results never mixed.

Synthetic seed-0 results are measured (see `CURRENT-STATE.md`). This repository holds no sample results; sample figures come only from the human's run. Any mock-up must show a real run or be watermarked SYNTHETIC.

---

## 12. Innovation and problem solving

| Innovation | Problem it solves |
|---|---|
| Contract precedence ladder (Clause 1.4) and arithmetic (Clause 1.3) encoded | Which document governs when two disagree |
| Time- and edition-aware provision resolver | Rules keep changing |
| AUTHORITY CONFLICT verdict | Silent wrong guesses |
| Refutation battery (Skeptic) | False alarms |
| Effective-false-positive budget and rule circuit breaker | Noisy tools lose officer trust |
| Assurance harness: seeded defects, coverage certificate (residual estimate not built) | Unprovable accuracy claims |
| Evidence-first workbench (blind-first mode not built) | Automation bias |
| Claim ledger on one chainage axis | Cross-document comparison at scale |
| Sealed, self-hosted design | Confidentiality |

---

## 13. Why this is a strong entry

| Criterion | What we show | Evidence behind it |
|---|---|---|
| Innovation (30) | Precedence ladder; time-aware resolver; refutation battery; assurance harness | Grounded in NHAI's own contract text or published method (F2, F4, F6) |
| Feasibility (30) | Deterministic core on CPU; four deep rule cards; live run on real sample; seeded-defect scoreboard | Real-sample run, frozen test set, misses shown |
| Scalability and sustainability (20) | Plug-in rule registry with provenance; same images from hackathon to production; resumable jobs; export keyed to project code; proposed DPR data annexure | Effective dates and editions are first-class; circuit breaker retires noisy rules |
| Presentation and documentation (20) | Concept note, accuracy card, coverage certificate, limitations, architecture, source code | Every number has a method, interval and data split |

**Position against NHAI's existing tools.** NHAI reportedly runs a Technical Schedule Analyzer (Schedules B and C against codes) and Margsarthi [R5]. Roadster does not duplicate them: it reconciles claims across Schedules A to D, reports, drawing callouts and BOQs, adjudicates by contract precedence, measures its own assurance, and can consume NHAI's structured standards repository.

**Honest strength rating: strong but conditional.** The idea is differentiated. Winning requires a live run on the real sample with honest numbers and at least one finding the judges recognise as real. A polished demo without that will lose to a plainer one with it.

---

## 14. Limitations
- No general chatbot, rate analysis or automated approval.
- Drawing understanding is limited: written callouts are the source of values; drawings are never scaled for a governing value. Drawing review beyond text callouts and a symbol detector are roadmap; vision-based callout association (V2â€“V3) is optional and depends on the GPU.
- Geospatial checking is limited to KMZ chainage spacing (Advisory unless large); broader geospatial checks are roadmap.
- Only four rule cards, each needing licensed primary text and expert sign-off for Critical or Major.
- At DPR stage, precedence under Clause 1.4 is a prediction.
- A residual-defect estimate is not built.
- Seeded defects are synthetic; small sample sizes give wide intervals.

## 15. Further development
Adapters to NHAI's structured standards repository and Data Lake; geospatial checks from alignment files; drawing review beyond text callouts; furniture symbol detector; consultant-level quality statistics; machine-readable DPR data annexure; pilot and NHAI-wide rollout.

---

## 16. Risks

| Risk | Mitigation | Early signal |
|---|---|---|
| GPU quota not granted | Request at once; CPU-only mode; ask for Hyderabad too | No approval by 6 Dec morning (original schedule) |
| NHAI does not approve cloud | Same containers on team machine | No written reply by 6 Dec evening (original schedule) |
| New models misbehave | Gateway, bake-off, mature default | Bake-off fails thresholds |
| Cold start stalls demo | Volume snapshot, warm window, prerecorded fallback | First load over five minutes |
| Cloud misconfiguration leaks data | Service control policies, no egress, no public IPs, private buckets, review before loading sample | Any public IP or bucket flagged |
| Over-engineering | Tier discipline; Compose first, ECS later | Tier A not working by 6 Dec evening (original schedule) |
| Reported anomalies are extraction artefacts | Verify against source | Lead cannot be reproduced |
| Licence surprise | Licence manifest; avoid AGPL | Dependency without recorded licence |

---
