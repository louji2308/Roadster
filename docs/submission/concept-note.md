# Roadster — concept note

## Solution and intended use
Roadster is a local prototype to assist officers reviewing detailed project reports
(DPRs). It organises extracted assertions on a chainage spine and highlights
potential inconsistencies across documents and schedules, with supporting evidence.
It is a decision-support tool, not an approval or enforcement authority.

## Methodology
1. Extract source assertions and their locations into a claim ledger; normalise
   headers, quantities and chainage without discarding their provenance.
2. Apply deterministic checks, including schedule and cross-document comparisons,
   contract precedence and applicable provision resolution where supported.
3. Challenge candidate findings with refutation checks, and abstain where evidence
   or authority is inadequate or conflicting.
4. Present evidence, explanations and review status to an officer, alongside
   coverage and assurance information where available.

Code, rather than a language model, determines arithmetic and rule outcomes.
Precedence at DPR stage is a prediction, not a legal determination. Officers must
inspect the underlying documents and exercise independent judgement.

## Stack
The prototype uses Python, FastAPI, Pydantic, SQLAlchemy and SQLite for local
processing and persistence; PDF, spreadsheet and presentation libraries for
document handling; and React, TypeScript, Vite and Tailwind for the interface.
Tests use Python and browser tooling. The intended processing pipeline is local.

Machine-generated material is for officer review. Synthetic material must be
identified as synthetic and kept separate from real results.

## Validation and submission status

On synthetic seed-0 (measured 2026-12-08), the recorded scorer detected 14 of 23
expected defects (60.87% recall). Automated precision was 16 of 19 mapped raised
findings (84.21%), using page-level anchors; this method has limitations.
Source-validated precision was 1 of 65 raised findings (1.54%), with 42 of 65
evaluated (64.62%); inconclusive findings remain in the precision denominator. See
[`precision.md`](precision.md) for the methods and breakdown.

H05 was not silent: an `EDITION-CITATION` finding shares its anchor. D05, D08,
D09, D12, D16, D17 and D19 were not detected. See
[`undetected-families.md`](undetected-families.md). Real-document benchmarking
is pending the human's written waiver. The human alone produces sample outputs
on the human's machine using `make sample-run`, `make sample-summary` and
`make sample-export`; those outputs are not committed.

The submission deadline is Mon 14 Dec 2026, 11:00 IST, per the owner's direction.

Prototype; confers no right or preference in any NHAI procurement.
