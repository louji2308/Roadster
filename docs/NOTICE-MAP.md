# Notice map: deliverables and evaluation criteria

Prototype; confers no right or preference in any NHAI procurement.

Machine outputs are marked MACHINE-GENERATED — FOR OFFICER REVIEW. This map shows which file answers each item of the NHAI Hackathon 8.0 notice (`docs/Hackathon Notice.pdf`). Links are relative to `docs/`. "Open" means the content is not yet produced.

## 1. Deliverables (notice page 2)

| # | Deliverable (shortened from the notice) | File that answers it | Status |
|---|---|---|---|
| 1 | Concept note: solution, methodology, technology stack, intended application | [CONCEPT-NOTE.md](CONCEPT-NOTE.md) | done |
| 2 | Demonstration of technical schedule validation and cross-document consistency checking | Demo script written: `docs/DEMO.md` (P6-08). The recording is the owner's (P8-04). Rules: [VALIDATION.md](VALIDATION.md). Public run counts: [STATUS.md](STATUS.md) | open |
| 3 | Sample outputs with discrepancies, source documents, pages, tables and evidence | None produced yet. Sample run and triage are H-08. Sample outputs stay out of the repository ([DATA-HANDLING.md](DATA-HANDLING.md)) | open |
| 4 | Technical documentation: architecture, validation logic, performance and accuracy, limitations, further development | [ARCHITECTURE.md](ARCHITECTURE.md), [VALIDATION.md](VALIDATION.md), [ACCURACY.md](ACCURACY.md), [LIMITATIONS.md](LIMITATIONS.md) (roadmap in its §8) | done; no measured accuracy figure yet |
| 5 | Source code of the prototype with technical documentation | [roadster/](../roadster/), [ui/](../ui/), [contracts/](../contracts/), [registry/](../registry/), [policy/](../policy/), [tests/](../tests/), [docker/compose.yaml](../docker/compose.yaml). The source archive is rebuilt at P7 with [tools/build_archive.py](../tools/build_archive.py) | open: archive not yet rebuilt |

## 2. Evaluation criteria (notice page 3, 100 marks)

| Criterion | Marks | Files that answer it | What the files show |
|---|---|---|---|
| Innovation level | 30 | [CONCEPT-NOTE.md](CONCEPT-NOTE.md) §3; [VALIDATION.md](VALIDATION.md) §5 | Claim ledger; the contract's precedence ladder (Clause 1.4); the Skeptic; categorical confidence |
| Feasibility | 30 | [STATUS.md](STATUS.md); [ACCURACY.md](ACCURACY.md) §6; [ARCHITECTURE.md](ARCHITECTURE.md) §5 | The public run completes end to end; 50 known-answer tests pass and 2 are xfail; the stack runs locally |
| Scalability and sustainability | 20 | [ARCHITECTURE.md](ARCHITECTURE.md) §6 and §9; [LIMITATIONS.md](LIMITATIONS.md) §8 | Rules, precedence and severity are data files (registry/, policy/); one local Docker service, build not verified; roadmap and limits named |
| Presentation and documentation | 20 | This file; [DATA-HANDLING.md](DATA-HANDLING.md); [LIMITATIONS.md](LIMITATIONS.md) | One document per topic; limits and open items are stated; demonstration recording is open (H-09) |

## 3. Open risks for this submission

- **Date.** The notice gives the final submission as 07.12.2026, 11:00 AM (notice page 3). The owner's working deadline is 14 Dec 2026, 11:00 IST. PLAN D-15 works to 14 Dec 2026, 11:00 IST, on the owner's statement. No written extension is in the repository (PLAN H-01, open).
- **Sample output.** The sample run and officer triage (H-08) are not done, so no sample output exists yet.
- **Demonstration and upload.** The recording and portal upload (H-09) are not done.
- **Rule sources.** All rule cards are provenance C, so rules that depend on them are advisory (`docs/VALIDATION.md` §2). H-07 and P3-13 are open.
- **Review.** None of this has been reviewed by NHAI.

Prototype; confers no right or preference in any NHAI procurement.
