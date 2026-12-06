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

Prototype; confers no right or preference in any NHAI procurement.
