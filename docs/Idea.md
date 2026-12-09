# Roadster — The Idea
NHAI Hackathon 8.0 · DPR validation platform · prepared 5 Dec 2026 · final submission 7 Dec 2026, 11:00 AM

Role of this file: what NHAI asks for, the problem, every problem we solve, and the full solution. Companion files: `docs/archive/Tools & technologies.md` and `docs/archive/Architecture.md`.

Evidence tags: [P] primary source, [S] secondary or trade press, [V] vendor-run, [I] our inference. [R#] points to the reference list at the end (R29–R37 are in `docs/archive/Tools & technologies.md`).

---

## 1. What NHAI expects (from the public notice)

**Objective.** Identify innovative, AI-enabled solutions for automating checks involved in the review and validation of Detailed Project Reports (DPRs) for National Highway projects, to improve the efficiency, consistency and traceability of DPR appraisal.

**Problem as NHAI states it.** A DPR typically runs into several thousand pages of reports, drawings, technical schedules, BOQs, cost estimates, survey data and investigation reports. Review is largely manual. As a result:
- the volume cannot always be examined exhaustively, so review tends to be sample-based;
- quality and consistency of observations depend on the reviewing officer's experience and workload;
- compliance with IRC Codes, MoRTH Specifications and NHAI/Ministry circulars is verified manually against a continuously evolving body of references;
- quantities and cost estimates are checked arithmetically on a sample basis, so errors, duplicated items and inconsistencies often surface only at execution.

**Areas solutions may address.**
1. Automated information extraction from reports, technical schedules, tables, drawings, General Arrangement Drawings (GADs), BOQs and cost estimates.
2. Technical validation of design parameters, including geometric parameters, against IRC Codes, MoRTH requirements and other provisions.
3. Technical schedule validation against reports, design chapters, drawings and supporting documents (chainages, structure details, dimensions and other parameters).
4. Completeness and consistency checks across documents, schedules, drawings and estimates.
5. Automated generation of structured review observations with deficiencies, supporting evidence, source references and applicable requirements.

**Expected characteristics.** Focus on reliability, explainability and practical utility rather than a general-purpose document chatbot. Preferably:
- link every observation to its evidence (document, chapter, page, table or drawing reference, extracted value, code clause relied upon) with a suggested compliance action;
- classify by severity (Critical, Major, Minor, Advisory);
- confine generated content to what the source documents and cited references support;
- assist, not replace, NHAI's Principal and Domain Experts and Appraisal Committees, with all machine findings clearly marked for officer review.

**Deliverables.** A working prototype or proof of concept using the sample material, with:
1. concept note (solution, methodology, technology stack, intended application);
2. demonstration of technical schedule validation and cross-document consistency checking;
3. sample outputs identifying discrepancies with source references and evidence;
4. technical documentation (architecture, validation logic, performance/accuracy assessment, limitations, potential for further development);
5. source code with documentation.

**Evaluation (100 marks).** Innovation 30 · Feasibility 30 · Scalability and Sustainability 20 · Presentation and Documentation 20.

**Who may take part.** Start-ups, AI/ML and software companies, document-intelligence, Computer Vision, GIS/BIM and engineering technology firms, academic and research institutions. Teams combining AI/software with highway engineering expertise are encouraged.

**Prizes.** ₹2,00,000 · ₹1,00,000 · ₹50,000.

**Dates.** Problem statement and registration: 26.11.2026. Final submission: 07.12.2026, 11:00 AM.

**Terms.**
- Teams bear all expenses of developing their solution or PoC.
- Sample DPR material is solely for this Hackathon; it shall not be shared, published or used for any other purpose.
- Participation or result confers no right or preference in any NHAI procurement.
- NHAI may cancel the event at any stage without assigning reason.
- NHAI may disqualify any team at any stage.

---

## 2. The idea on one page

**Problem.** DPR review is manual and sample-based, so mismatches between schedules, reports, drawings and BOQs, and non-compliance with a fast-changing body of IRC and MoRTH provisions, surface at execution, where audits link deficient DPRs to hundreds of crores of change-of-scope cost [R11].

**Solution.** Roadster turns a DPR package into a ledger of source-anchored claims on one chainage axis, adjudicates each disagreement under the contract's own precedence rules and the provision that governed at the time, tries to refute its own findings, and gives the officer evidence-first observations plus a measured accuracy card and a coverage certificate.

**Innovation.** It is contract-aware. It encodes NHAI's own Clause 1.4 precedence ladder and Clause 1.3 arithmetic convention [R16]; it resolves which code edition or circular governed using formal conflict rules, returning an explicit AUTHORITY CONFLICT verdict when they deadlock; it challenges every finding with a refutation battery held to an effective-false-positive budget; and it ships an assurance harness (seeded defects, coverage certificate, indicative residual-defect estimate) instead of one headline accuracy number.

**Fit.** It maps to every "expected characteristic" in the notice and to both demo deliverables, and it complements rather than duplicates the Technical Schedule Analyzer and Margsarthi that NHAI reportedly already runs [R5].

**What we show live (three acts).**
1. A real schedule row with both source anchors, normalised values, and the source that governs under Clause 1.4.
2. A legitimate difference and an authority conflict, each handled without a false alarm.
3. The accuracy card including a miss, the coverage certificate, and an officer's "not useful" click demoting a rule.

**What we deliberately do not build.** A general chatbot; drawing understanding beyond text-layer callouts; rate analysis; geospatial checks; automated approval. Each is stated as roadmap or limitation.
(The later technical architecture adds vision reading of drawing callouts and a KMZ chainage check; see `Architecture.md`, sections 7 and 8.)

---

## 3. The main problem

The main problem is that **a DPR is too large to verify exhaustively by hand, its documents disagree with each other, the reference rules keep changing, and the errors surface only at execution, when they are expensive.**

What the audit record shows:
- CAG found ₹856.80 crore of change-of-scope spend on 23 NHAI PPP projects, ₹662.53 crore of it attributed to deficient DPRs or feasibility reports [R11].
- On Delhi–Gurgaon, critical items omitted from the DPR became ₹146.62 crore of change-of-scope orders, 21 per cent of project cost [R14].
- Older NHAI audits found bituminous quantity per unit length varying up to 12.8 times across 23 stretches, and awarded versus executed cost differing by 12.26 to 86.82 per cent on nine stretches [R13].
- A state-road audit found correct estimated quantities for only 43 of 1,103 items [R15].
- The Bharatmala audit found DPRs not appraised with due diligence, and different specifications adopted at execution than the DPR prescribed [R12].

So quantities, omissions and specification drift are the money defects.

---

## 4. All the problems we solve

| # | Problem | How Roadster solves it | Section |
|---|---|---|---|
| 1 | Volume too large; review is sample-based | Every page goes into one claim ledger; coverage certificate shows what was and was not checked | 6.1, 6.9 |
| 2 | Quality depends on the officer's experience and workload | Same deterministic rules and refutation tests on every DPR | 6.2–6.5 |
| 3 | Compliance checked manually against evolving references | Edition- and time-aware provision resolver | 6.3 |
| 4 | Two documents disagree; which one governs? | Contract precedence engine; abstains on ambiguity | 6.2 |
| 5 | Two provisions conflict | AUTHORITY CONFLICT verdict with both sources | 6.3 |
| 6 | Schedules, reports, drawings and BOQs carry mismatched values | Claim ledger and chainage spine; cross-document comparison | 6.1 |
| 7 | Chainage written in many formats; Schedule A uses existing, Schedule B uses design chainage | All parsed to metres; existing-to-design map; basis-aware comparison | 6.1 |
| 8 | Messy tables: header variants, span strings, several width definitions, "NIL" tables | Header normaliser, span-arrangement grammar, four empty states | 6.1 |
| 9 | Merged cells break extraction | Lattice-first extraction with Docling fallback | 6.1, F10 |
| 10 | Arithmetic and rounding errors | Decimal recomputation under Clause 1.3 | 6.2 |
| 11 | Words and numerals disagree | Deterministic numerals-versus-words check | 6.2 |
| 12 | Count mismatches, missing or extra structures, chainage transposition or outside project limits, basis mixing, attribute drift | Defect families checked and seeded | 6.10 |
| 13 | BOQ duplicates, unit and quantity-versus-length errors | Defect family checks; subtotal refutation test | 6.4, 6.10 |
| 14 | Inconsistent edition citations; code-limit violations | Provision resolver and rule cards | 6.3 |
| 15 | Project-identity mismatch and sheet gaps | Defect families checked | 6.10 |
| 16 | Missing information | Completeness rules keyed to NHAI's own DPR checklist | 6.11 |
| 17 | False alarms destroy officer trust | Skeptic, not-useful budget, rule circuit breaker | 6.4, 6.8 |
| 18 | Over-reliance on machine verdicts | Evidence-first screen, descriptive wording, blind-first audit | 6.9 |
| 19 | AI hallucinating values or clauses | Numbers copied from source tokens; model never supplies clause text, numbers or severity | 6.1, 6.7 |
| 20 | No honest measure of accuracy | Seeded defects, intervals, coverage certificate, residual estimate | 6.10 |
| 21 | Follow-up on resubmission | Closure tracker marks each observation closed, open or new | 6.9 |
| 22 | Findings must reach NHAI's systems | Export keyed to the unique project code | F12 |

---

## 5. Findings that shaped the design

**F1. NHAI already has in-house AI, and the judges know it. [S]** A June 2026 trade report says NHAI has deployed a Technical Schedule Analyzer that checks quantities and specifications in Schedules B and C against IRC codes, MoRTH norms and NHAI standards, alongside Margsarthi, a source-linked assistant trained on circulars, Acts and codes that has handled over 50,000 queries from about 1,100 users. AI-assisted drawing review is under development, and officials stress assistance, not replacement [R5]. A second site repeats the Schedule B and C scope [R6]. *So:* a schedule-versus-code checker or a Q&A chat will look redundant. The gap the notice itself names is cross-document consistency, so we build there and make outputs interoperable with NHAI's structured standards repository. This rests on trade press; confirm scope with the organisers if possible.

**F2. The contract is already a rulebook for cross-document conflicts. [P]** NHAI's model agreements, from a 2009 concession agreement to the 2022 standard EPC, carry Clause 1.4, "Priority of agreements and errors/discrepancies" [R16]. In substance: the Agreement prevails over other documents forming part of it; Clauses prevail over Schedules and Schedules over Annexes; between two Schedules the one relevant to the issue prevails; Specifications and Standards prevail over the written description on Drawings; a written dimension prevails over a scaled one; words prevail over numerals. Clause 1.3 fixes arithmetic: two decimal places, rounding up when the third digit is 5 or more [R16]. The model Schedule A Annex-I carries the existing-to-design chainage relationship, and Schedule D Annex-I lists project-specific deviations that apply notwithstanding the general standards [R17]. *So:* the chainage map, precedence ladder, rounding rule and specific-over-general layer are all in the contract. We encode them instead of inventing them.

**F3. The defect record tells us what to check and what to seed. [P]** The audit figures in section 3 [R11–R15]. *So:* arithmetic, count, completeness and attribute-drift families come first; an internal peer-quantity outlier check is a cheap Advisory add-on.

**F4. Reference values drift, and the web disagrees with itself. [P]** A MoRTH letter notes that SP:73-2018 raised the open-country paved shoulder from 1.5 m in the 2015 edition to 2.5 m [R21]. [S] A law-firm summary of a later circular says IRC:73-2023 sets 1.5 m paved and 1.0 m earthen for two-lane highways, and 2.0 m and 1.5 m for four, six and eight lanes, applying to bids within 60 days of the circular [R20]; the circular itself was not read. For plain terrain, an old MoRTH circular excerpt gives a ruling minimum radius of 360 m, course slides on IRC:73-2023 give 400 m desirable and 250 m absolute for NH/SH in plain and rolling terrain, and an SEO page gives 1700 m. These may differ by edition or definition, and one looks wrong [R22]. The IRC's 2026 catalogue lists IRC:73-2023 as the first revision for non-urban roads and IRC:86-2018 as the urban standard [R19], yet one top web result presents IRC:86 as the newer rural standard [R22]. A development corpus based on IRC:73-1980 is therefore two editions stale. *So:* every rule card carries edition, source and a provenance grade, and only primary-sourced rules may raise Critical or Major findings.

**F5. Real schedule tables are messy in predictable ways. [P]** Public NHAI and NHIDCL schedules use many header variants for one idea ("No. of Spans with span length", "Span Arrangement (No. x Span Length)", "No. of Span x Clear Span"), several width definitions (deck width, total outer width, carriageway width), strings such as "3 x 47.3" or "1 span with 12 m span length", "NIL" tables, and a different chainage basis in Schedule A (existing) than in Schedule B (design) [R18]. *So:* a header normaliser, a span-arrangement grammar, explicit NIL-versus-missing handling and basis-aware comparison are core, not polish.

**F6. When priority principles themselves conflict, abstain. [S]** Legal-reasoning research names three standard resolvers: higher authority (lex superior), more specific (lex specialis) and later (lex posterior). They can block each other, for example a newer rule from a lower authority against an older one from a higher authority [R26]. Norms also have separate times for being in force and being applicable [R26]. *So:* the resolver applies the ladder deterministically and returns AUTHORITY CONFLICT on deadlock instead of guessing.

**F7. Officers judge a tool by its effective false-positive rate. [P]** Google's analysis infrastructure counts an issue as an effective false positive when the user takes no positive action, treats the user's perception as the truth, targets under 10 per cent "not useful" for code-review checks, and customises per project rather than per user [R23]. *So:* we measure "not useful" per rule, set a budget per severity tier, and let the system demote a rule that exceeds it.

**F8. Explanations do not cure automation bias. [P]** Over-reliance on decision support persists among experts; explanations raise acceptance without reliably improving accuracy; prescriptive advice biases decisions more than descriptive evidence [R25]. *So:* values and anchors first, verdict second, descriptive wording, and a blind-first audit mode on a random sample.

**F9. You cannot prove a checker found everything, but you can bound the claim honestly. [P]** Inspection research estimates residual defects from the overlap between independent reviewers (capture–recapture), but the estimates tend to underestimate when assumptions fail and are fragile with only two reviewers [R24]. *So:* seeded-defect recall by family with exact intervals, and a residual-defect estimate only as an indicative, caveated figure.

**F10. Ruled tables are easy; merged cells are not. [S/V]** Line-based extraction handles ruled tables well, merged spans are where tools diverge, and Docling's structured output preserves spans [R27]. NHAI schedules are Word-exported with ruled tables [I], which favours a lattice-first approach. *So:* lattice-first extraction, Docling fallback, and a second read only where the two disagree or the value feeds a Critical or Major finding.

**F11. The judging context rewards deployability and credibility.** NHAI's earlier hackathon used the same four criteria [R2]. A comparable government AI contest judged on innovation, scalability and applicability in the workflow and named a deployment path for winners [R3]. One national contest ended with no prize recommended after seven finalists presented [R4]. *So:* a pilot path and conservative claims matter as much as novelty.

**F12. There is a natural integration surface. [P/S]** The DPR Cell exists to bring uniformity to DPR review [R7]. NHAI's Data Lake has modules for DPR deliverables, DPR change of scope, and appraisal and approval, and projects carry unique project codes [R8]. *So:* observations export keyed to the unique project code.

---

## 6. The proposed solution in detail

Roadster has eleven working parts, each specified to the level a team can build from.

### 6.1 Claim ledger and chainage spine
- A claim records: entity type, attribute, literal source text, canonical value (Decimal), unit, chainage in metres, chainage basis (existing or design), document and revision, page and bounding box or sheet and cell, extractor, and confidence. Numbers are copied from source tokens, never generated.
- **Chainage spine.** Parse every format (12+480, 12.480, Km 12/480) to metres. Take the existing-to-design map from the project's own Schedule A Annex-I table when present [R17]; infer it only as a fallback and mark every map-dependent finding as lower confidence.
- **Header normaliser** (trained, 6.6) maps column headers to canonical fields. A **span-arrangement grammar** parses "N x L", "N span(s) of L m", "1 span with 12 m span length" and trailing footnote asterisks. Derived quantities (total vent way = N × L; overall length) are stored as derived claims that keep their operands.
- **Four distinct empty states:** explicit NIL, missing, unreadable, and document-not-supplied. Each has its own finding type.

### 6.2 Contract precedence engine
Applies the model agreement's own conflict rules [R16].

| Contract rule (paraphrased) | Engine behaviour |
|---|---|
| Agreement prevails over other documents forming part of it or referred to by it | A report chapter not referred to by the Agreement gets the flag "no contractual precedence"; the officer must reconcile |
| Schedules prevail over Annexes; between two Schedules, the one relevant to the issue prevails | An issue-to-schedule map (existing site facts: A; proposed works: B; facilities: C; standards and deviations: D) names the predicted governing source. If the map is not unique, the finding is "precedence ambiguous", itself valuable because ambiguity turns into a dispute after award |
| Specifications and Standards prevail over the written description on a drawing | A drawing note contradicting a Schedule D clause is reported with Schedule D as governing source |
| A written dimension prevails over a scaled one | We never scale drawings; drawing-derived values come only from written callouts |
| Words prevail over numerals | Deterministic numerals-versus-words check on every amount and quantity written in both forms |
| Arithmetic to two decimals, third digit 5 or more rounds up (Clause 1.3) | All recomputation uses Decimal with round-half-up at two places; the rounding stage is declared in the evidence |

**Caveat.** Clause 1.4 governs the executed agreement. At DPR stage the engine predicts how the model clause would resolve the conflict and says that it is a prediction. [I]

### 6.3 Provision resolver (edition- and time-aware)
A registry entry holds: provision ID; authority level (statute, MoRTH circular, IRC code, NHAI circular, project schedule); edition and issue date; applicability window (for example, bids submitted within N days of release); scope conditions (terrain, lanes, section type, design speed); parameter, threshold and unit; citation with page; provenance grade **A** (primary text, page cited), **B** (official circular), **C** (secondary, Advisory only); and unit tests.

**Resolution order.**
1. Gather candidate provisions for the claim's scope.
2. Discard those not in force or not applicable at the project's bid or DPR date.
3. Apply a Schedule D deviation first (specific, contract-level).
4. Among the rest, prefer higher authority, then the later provision within the same authority level.
5. If specificity, authority and recency point to different winners, return AUTHORITY CONFLICT with both candidates and sources. Never pick silently.
6. Separately flag documents that cite different editions of the same code.

**Worked example (illustrative; values unverified, see F4).** A measured 1.5 m paved shoulder is non-compliant under one edition and compliant under another. Roadster states which provision governs for the project's bid date, or raises AUTHORITY CONFLICT when the schedules cite an edition that a later circular superseded.

**Rule cards in the build: four, each deep.**
1. Paved and earthen shoulder width with its edition timeline.
2. Design speed versus minimum horizontal radius, using R = V² / (127(e + f)) as the cross-check.
3. Maximum superelevation.
4. Gradient limits by terrain.

All four are geometric, so they can run on structured curve and profile data if the sample has it. Each needs licensed primary text and expert sign-off before it can raise Critical or Major.

### 6.4 Skeptic: the refutation battery
Every candidate finding must survive these tests. Each can clear, downgrade or reclassify it.
1. **Basis:** could both values be right under existing versus design chainage?
2. **Revision:** do both claims come from the same revision?
3. **Definition:** do the two widths or lengths use the same definition (deck versus carriageway; overall versus clear span)?
4. **Read:** could a confusable (6/9, 0/8, 1/7, dropped decimal point or sign) explain it? Re-read with the second extractor.
5. **Provision:** would another edition, circular or Schedule D deviation make the claim compliant?
6. **Subtotal:** is the "duplicate" actually a subtotal or carried-forward line?
7. **Rounding:** does Clause 1.3 rounding explain the difference?

The officer sees "survived 7 of 7" or the reason for a downgrade, and the legitimate-difference explanation when one applies.

### 6.5 Verdicts and severity
**Six verdicts:**
- CONFLICT — two anchored values disagree.
- NON-COMPLIANT — a value violates an applicable, active provision.
- LEGITIMATE DIFFERENCE — explained.
- INCONCLUSIVE — cannot read or attribute; states exactly what the officer must resolve.
- AUTHORITY CONFLICT — provisions deadlock.
- VERIFIED — agreement shown with both anchors.

**Severity** (Critical, Major, Minor, Advisory) comes from an editable policy file. The calibrator changes confidence, never severity. A Critical finding requires provenance A or B, two independent reads that agree, and survival of every applicable refutation test.

### 6.6 What is trained, exactly
1. **Header-to-field classifier.** Character n-gram features with a linear model, trained on headers harvested from many public NHAI and NHIDCL schedules [R18]. Evaluated leave-one-project-out; reported as accuracy and abstention rate on unseen projects. It replaces a growing synonym list.
2. **Finding-confidence calibrator.** Logistic regression with isotonic calibration. Features: reads agreeing, source type, defect family, margin to tolerance, chainage-map dependence, confusable flag, refutation tests survived. Trained on seeded defects plus hard negatives. Reported as Brier score, expected calibration error and a reliability plot.
3. **Entity matcher.** Fellegi–Sunter parameters estimated by EM (Splink) over structure type, chainage proximity and identifiers, abstaining below a margin.

Training data is public schedules and synthetic packages only. The confidential sample is a frozen test set. We never tune on it, because the accuracy card would then mean nothing, and we never ship anything derived from it. All three models train on CPU in minutes. [I]

### 6.7 Where retrieval fits
"Provision memory" retrieves candidate provisions by exact ID, BM25 and optional embeddings, so free-text citations in schedules (for example "as per IRC:SP:73-2018") resolve to registry entries. **Retrieval proposes; the registry disposes.** A retrieved clause is usable only if it resolves to a registry ID with provenance grade, edition and window. The language model never supplies clause text, numbers or severity. NHAI's Margsarthi already covers open question answering [R5]; ours is structured for adjudication, and the product has no chat panel.

### 6.8 Autonomy with a ceiling
- Level 0: manual. Level 1: assisted extraction. Level 2: auto-processing and auto-triage (drop a package, receive ranked observations). Level 3, auto-action, is **excluded by design**, because the notice requires officer review, NHAI says accountability stays with officers [R5], and automation bias is real [R25].
- Autonomy is applied to quality control instead. Each rule has a rolling "not useful" rate; when it exceeds its tier's budget, a circuit breaker demotes the rule to Advisory and notifies the rule owner. Demotions are logged and reversible. The system governs the checker, not the decision.
- Jobs are resumable and de-duplicated by content hash.

### 6.9 Officer workbench
- **Evidence first.** Two cropped source regions side by side, extracted values and normalisation visible, verdict beneath in descriptive wording ("Schedule B states X; Chapter 6 states Y").
- **Actions:** confirm, not useful (with reason code), resolved, follow-up, remarks.
- Suppression is per project with a reason, never per user.
- **Blind-first audit mode.** For a random sample, the officer records their own reading before the machine verdict is revealed. This measures assistance and supplies the overlap for the residual estimate.
- **Coverage certificate.** Per rule: eligible, checked, unassessed and reviewed counts, with unreadable sheets named.
- **Closure tracker.** On resubmission, re-run and mark each earlier observation closed, open or new.
- **Export:** observation letter and workbook, every machine-generated line marked for officer review.

### 6.10 Assurance engine
- **Seeded-defect injector.** Families drawn from F3 and the contract: arithmetic; numerals not equal to words; chainage transposition; chainage outside project limits; basis mixing; attribute drift (span arrangement, width); count mismatch; missing or extra structure; inconsistent edition citation; code-limit violation; BOQ duplicate, unit or quantity-versus-length; project-identity mismatch; sheet gap. Plus **hard negatives**: legitimate differences that must not fire.
- **Metamorphic tests** (outputs must not change): re-express chainage formats; rewrite km as m; reorder rows; rebase a section through a declared station equation; swap a header synonym.
- **Reporting.** Recall and precision by family and severity tier with Wilson intervals. For a family with n seeded trials and no misses, the 95 per cent lower bound on recall is roughly 1 − 3/n (n = 30 gives about 90 per cent). Abstention rate and run time are reported too.
- **Residual estimate.** Chapman form of the two-source estimator, N̂ = (n1 + 1)(n2 + 1)/(m + 1) − 1, using confirmed machine findings (n1), confirmed officer findings (n2) and their overlap (m). Labelled indicative and probably an underestimate [R24].
- Real and synthetic results are never mixed in one table. Planted defects are never presented as NHAI findings.

### 6.11 Completeness rules
Completeness checks are keyed to the stage-wise DPR checklist that appears as an appendix in public NHAI and MoRTH DPR RFPs, including the technical-schedules stage [R10]. Every "missing item" therefore cites a checklist NHAI itself issued. Roadmap (not built now): aggregate findings by consultant to inform the consultant-rating criteria those RFPs already contain [R9, R10]. [I]

---

## 7. Decision log

| # | Decision | Options considered | Choice | Why |
|---|---|---|---|---|
| D1 | Positioning vs NHAI tools | Standalone checker; chatbot; complement | Complement: cross-document, adjudication, assurance, interoperable | F1 |
| D2 | What decides a conflict | Newest document; schedule always wins; contract ladder | Contract ladder, abstain on ambiguity or deadlock | F2, F6 |
| D3 | Role of the language model | Everywhere; nowhere; bounded | Bounded to reading, drafting and mapping; never numbers, clauses or severity | Verification principle |
| D4 | Training | Fine-tune an LLM; none; small models | Three small CPU models on public and synthetic data; sample is test-only | Time, Clause C1 (confidentiality term), honest evaluation |
| D5 | Retrieval | Chat over codes; structured registry | Registry with retrieval as a proposer | F4, F1 |
| D6 | Extraction | ML-first; rules-first | Lattice-first, Docling fallback, OCR only for scans | F10 |
| D7 | Second read | Every page; on demand | Only for values feeding Critical or Major findings, or on disagreement | Cost and time |
| D8 | Precision vs recall | Max recall; max precision; tiered | Tiered: Critical high precision, Advisory recall-leaning | F7 |
| D9 | Rule breadth | Twelve shallow; four deep | Four deep, with provenance and one edition timeline | F4 |
| D10 | Severity | Learned; policy file | Editable policy file | Auditability |
| D11 | Interface | Verdict-first; evidence-first | Evidence-first, descriptive, optional blind-first audit | F8 |
| D12 | Autonomy | Full; none; laddered | Ceiling at level 2, circuit breaker on rules | F7, F8 |
| D13 | Accuracy claims | One headline number; by family with intervals | By family, with intervals and a caveated residual estimate | F9 |
| D14 | Third parties | Hosted APIs; local | Local for anything touching the sample; hosted only for public or synthetic material | Clause C1 |
| D15 | Data standard | None; machine-readable DPR annexure | Propose as roadmap; our ledger schema is the draft | Scalability score |
| D16 | Demo data | Sample only; synthetic only; both | Real sample for the demo; synthetic negatives clearly labelled | Notice requires sample-based demo |

---

## 8. Scope

**Tier A (must be demonstrable):** claim ledger and chainage spine; header normaliser and span grammar; contract precedence engine including numerals-versus-words and Clause 1.3 arithmetic; four rule cards with provenance; the Skeptic; evidence-first workbench; seeded-defect scoreboard and coverage certificate; short concept note and architecture document.

**Tier B (if time allows):** blind-first audit mode; resubmission closure tracker; residual-defect estimate; peer-quantity outlier check; completeness rules from the DPR checklist.

**Tier C (roadmap):** adapters to NHAI's structured standards repository and Data Lake; geospatial checks from alignment files; drawing review beyond text callouts; consultant-level quality statistics; a proposed machine-readable DPR data annexure.

**Intended application.** Assisting the DPR Cell and appraisal officers in reviewing DPR packages, with observations exportable keyed to the unique project code.

---

## 9. References (R1–R28)
Grades: [P] primary, [S] secondary or trade press, [V] vendor-run. URLs as retrieved on 5 Dec 2026 or earlier.

- R1 [P] NHAI Hackathon 8.0 public notice (supplied PDF).
- R2 [S] 6th NHAI Innovation Hackathon summary: https://www.startupgrantsindia.com/6th-nhai-innovation-hackathon-retroreflectivity-solutions
- R3 [S] AB PM-JAY auto-adjudication hackathon winners: https://medicaldialogues.in/amp/news/health/ab-pm-jay-hackathon-2026-nha-recognises-winners-for-ai-solutions-in-healthcare-claims-170392
- R4 [P] Safer India Hackathon outcome: https://blog.mygov.in/?p=81133
- R5 [S] NHAI in-house AI (26 Jun 2026): https://www.constructionworld.in/transport-infrastructure/highways-and-roads-infrastructure/nhai-uses-in-house-ai-to-flag-highway-project-issues/93482
- R6 [S] Second report: https://clatgurukul.com/nhai-goes-ai-in-house-system-to-flag-faults-in-highway-project-reports-ai-governance-for-clat/
- R7 [P] NHAI press release on the DPR Cell (27 Jun 2024): https://nhai.gov.in/nhai/sites/default/files/2024-06/Press_Release_27-06-2024.pdf
- R8 [P] Data Lake modules and unique project codes: https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/PIU.html ; https://dic.gov.in/hi/datalake-3-0/ ; https://nhai.gov.in/nhai/sites/default/files/mix_file/Tech_Brochure.pdf
- R9 [P] MoRTH DPR consultancy RFP: https://morth.nic.in/sites/default/files/1-CCC-130.247-%20DPR%20RFP.pdf
- R10 [S] Public DPR RFP with stage-wise checklist: https://www.scribd.com/document/868274352/DPR-RFP
- R11 [P] CAG Report 36 of 2014, executive summary: https://cag.gov.in/uploads/download_audit_report/2013/Union_Performance_Commercial_PPP_Projects_Ministry_Road_Transport_Highways_36_2014_chapter_3_exe_summ.pdf
- R12 [P] CAG press release on Bharatmala Phase I: https://cag.gov.in/uploads/PressRelease/PR-PR-PRESS-RELEASE-ON-AUDIT-REPORT-NO-19-ENGLISH-064d5b601ef3ed6-18810489-064e83c8ccceda2-92720020.pdf
- R13 [P] Older CAG audits of NHAI: https://cag.gov.in/uploads/old_reports/union/union_performance/2004_2005/Commercial/Report_no_7/3-NHAI-Report.pdf ; https://calm.cag.gov.in//storage/media/5qT0D9lIlP8R5zuEhT8vayM5otjvjVuHAJ8ehCOk.pdf
- R14 [P] Parliamentary committee on the Delhi–Gurgaon DPR: https://eparlib.nic.in/bitstream/123456789/64602/1/15_Public_Undertakings_14.pdf
- R15 [P] CAG state-road audit chapter: https://cag.gov.in/uploads/download_audit_report/2024/chapter-6-066e1a6d4046861.97920649.pdf
- R16 [P] NHAI agreements with Clauses 1.3 and 1.4: https://nhai.gov.in/nhai/sites/default/files/mix_file/Revised_Standard_EPC_Agreement_updated_till_25_04_2022.pdf ; https://nhai.gov.in/nhai/sites/default/files/2020/EPC_Agreement_Schedules-Makhu_Town.pdf ; https://nhai.gov.in/nhai/sites/default/files/2020/DCA_29.pdf
- R17 [P] Model schedule comparison sheet: https://nhidcl.com/wp-content/uploads/2018/11/Comparision%20Schedules-17122018.pdf
- R18 [P] Public technical schedules: https://nhai.gov.in/nhai/sites/default/files/2020/Schedules_New_A_to_D.pdf ; https://nhai.gov.in/nhai/sites/default/files/2020/Technical_Schedules_A-D_H.pdf ; https://www.nhidcl.com/sites/default/files/tenders/tendors/uploads/3325a/ModifiedTechnicalSchedules.pdf
- R19 [P] IRC catalogue 2026: https://www.irc.nic.in/WriteReadData/LINKS/Updated%20Catalogue,%202026(1)ed1ad28e-67a2-4bfe-82c1-4c3b75fa9107.pdf
- R20 [S] Shoulder-width circular summary: https://foxmandal.in/News/new-guidelines-for-shoulder-widths-on-national-highways-announced/
- R21 [P] MoRTH letter on shoulder width and SP:73-2018: https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf
- R22 [P/S] Conflicting radius and edition sources: https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/302.11%20-%2026.7.84.pdf ; https://www.scribd.com/document/729275742/Module-2-Part-2 ; https://infralens.in/code/IRC-73
- R23 [P] Static-analysis lessons: https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf ; https://lup.lub.lu.se/search/files/91080778/ICSE_SEIP_2021_MEAN_final.pdf ; https://abseil.io/resources/swe-book/html/ch20.html
- R24 [P] Capture–recapture in inspections: https://lup.lub.lu.se/search/publication/282e2518-f7d2-49e0-bd9c-49934bcf9849 ; https://publica.fraunhofer.de/entities/publication/3ba204ed-5cda-4e58-9b87-9767a9b149c9 ; https://lup.lub.lu.se/record/42a2ed54-0713-4279-b13a-7309e568cb5f
- R25 [P] Automation bias: https://pmc.ncbi.nlm.nih.gov/articles/PMC3240751 ; https://link.springer.com/article/10.1007/s00146-025-02422-7 ; https://arxiv.org/pdf/2404.15187
- R26 [S] Norm-conflict resolution and temporal legal norms: https://arxiv.org/pdf/2410.10906 ; https://arxiv.org/pdf/1206.5833 ; https://arxiv.org/pdf/cs/9602101 ; https://core.ac.uk/download/480280649.pdf
- R27 [S/V] Table-extraction tooling: https://camelot-py.readthedocs.io/en/latest/user/comparison.html ; https://pypi.org/project/doc2mark/0.6.0/ ; https://dev.to/felipe_anyformat/extract-tables-from-a-pdf-2d0h
- R28 The team's two research dossiers (Markdown and HTML), with their own source lists. Their claims about the sample and about two public competitor projects are unverified.

**Limit of the research.** The sample was not opened, no code was run, licensed IRC text was not read, and some government PDFs could not be opened (robots restrictions). Where a summary was relied on instead of the document, the tag says so.
