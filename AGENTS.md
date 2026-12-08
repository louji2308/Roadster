# AGENTS.md — Roadster charter (v2.0, 8 Dec 2026)

Read this file, `PLAN.md` and `TODO.md` in full before any action. Do this at the start of every session and after any context compaction. Then continue from the first item marked `[~]`, or else the first `[ ]`.

## 1. What we build
Roadster: a local workbench that reviews a real highway DPR. The officer uploads a package; the system extracts it, validates it deterministically, refutes its own findings, and shows evidence-first results for officer review. Full scope: `PLAN.md` §1 and §4.

## 2. Rules that never change
1. **Sample confidentiality (D-16, D-17).** Never open, print, summarise or quote sample content. Sample folders live only under `~/roadster-private/`. Path-only operations are allowed. Nothing sample-derived goes into git, commits, reports, screenshots or logs. Only counts, flags and paths may be reported from a run.
2. **No AWS, no hosted AI (D-02, D-04).** No document, page, value or sample leaves the machine. AWS is a third party. No hosted OCR, LLM, vector or GPU service is used for any document.
3. **No seeded or synthetic product data (D-03).** No demo project, no mock API, no hard-coded findings, rules, metrics or sample copy. Test inputs are built in code and are never shown as results.
4. **Code decides, models do not (AGENTS v1 §2.2, kept).** Numbers are copied from source tokens. Arithmetic uses `Decimal` with round-half-up to two places. No `float` for quantities or chainage. No model sets compliance, arithmetic, severity or precedence.
5. **Severity and provenance (D-06).** CRITICAL or MAJOR needs provenance A or B for the governing rule, two agreeing reads, and survival of every applicable refutation test. Otherwise MINOR or ADVISORY.
6. **Abstain over guessing.** Unknown, unreadable or ambiguous values produce INCONCLUSIVE, UNREADABLE or AUTHORITY_CONFLICT, never a silent skip or a guess.
7. **Machine labels.** Every finding and export carries MACHINE-GENERATED — FOR OFFICER REVIEW. Confidence is a categorical level, never a probability (D-04).

## 3. How to work
- **One executor.** Work from `TODO.md`. Subagents may run read-only audits; they never edit the repo.
- **States.** Only `[ ]` NOT COMPLETED, `[~]` IN PROGRESS, `[x]` COMPLETED. One item is `[~]` at a time.
- **Done means evidence.** Mark `[x]` only when the item's done-criterion is met and an evidence line (command and result, or file path) is written under it.
- **Plan changes.** Scope or order changes go to the change log in `TODO.md` and to `PLAN.md` §3 or §10 with a reason. Never edit an item's wording to make it pass.
- **Human gates.** Items marked (H) and the gates in `PLAN.md` §6 belong to H. Use the stated default, record it, and continue where the default is safe.
- **Commits.** One item per commit, message `<ID>: <what>`. Push `main` after each phase exit.
- **Economy.** Read with `grep`, `sed -n`, `head`, `tail`. Run targeted tests while iterating; run `make verify` at phase exit. No duplicate documents: one doc per topic (`PLAN.md` D-12).
- **Reversible decisions** are made in five minutes and logged in `PLAN.md` §3. Irreversible or sample-related decisions go to H.

## 4. Repository map (target)
- `roadster/` Python package: `ingest/`, `extract/`, `ledger/`, `match/`, `engines/`, `skeptic/`, `pipeline/`, `registry/`, `export/`, `render/`, `workspace/`, `api/`, `metrics/`.
- `ui/` React workbench built from `docs/HTML Template.html` (see `docs/UI-MAP.md`).
- `registry/` rule cards, provisions, sources. `policy/` severity policy. `contracts/` API and models.
- `tests/` unit and known-answer tests. Inline inputs only.
- `docs/` one document per topic (D-12). `docs/archive/` holds superseded owner documents.
- `data/public/` public documents fetched by script, with checksums (gitignored).
- `~/roadster-private/` sample and sample-derived material. Outside the repo. Never read by agents.

## 5. Stop conditions
Stop and ask H (do not guess) when: a sample path would be read or written inside the repo; a change would publish anything; a deadline or submission rule is unclear; a dependency needs a paid or hosted service; or the same item has failed twice with the same error.
