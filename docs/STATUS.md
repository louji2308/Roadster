# Public-set pipeline status (P3-01 / P3-02)

Structure numbers only. No document text, values, chainages or names from the documents.
Machine-generated run summary. MACHINE-GENERATED — FOR OFFICER REVIEW.

## Fetch (tools/fetch_public.py, manifest in data/public/MANIFEST.csv, gitignored)

- Retrieved on: 2026-12-09
- URLs attempted: 8 (R9: 1, R18: 3, R21: 1, R22: 3)
- Fetched and saved as PDF: 3
- Failed: 5, all with status `NOT_PDF_text-html` (the server returned an HTML page, not a PDF)
  - r9_dpr_consultancy_rfp (R9)
  - r21_morth_shoulder_width_letter (R21)
  - r22_morth_compendium_302_11 (R22)
  - r22_scribd_module_2_part_2 (R22, secondary)
  - r22_infralens_irc_73 (R22, secondary, HTML page by design)

## Fetched documents

| File | SHA-256 | Ingest type | Ingest status | Pages | Pages read | Pages abstained |
|---|---|---|---|---|---|---|
| r18_nhai_schedules_a_to_d.pdf | 30ecb818685b02d04c211e692f16b3115950b0182340796faa47f35425ca0615 | OTHER | OK | 45 | 45 | 0 |
| r18_nhai_technical_schedules_a_d_h.pdf | 37f6ffaac42ded12344f8dfbbe65b7a8bda0300d8169f4b1d611af27a2cfd2b9 | OTHER | OK | 92 | 92 | 0 |
| r18_nhidcl_modified_technical_schedules.pdf | ff49eae20ad4b59deec4da4e4406fd49878e6295c427d6b1eeb3ea6d0871bb51 | OTHER | OK | 99 | 99 | 0 |

Total pages read: 236. Pages unread: 0. Revision: unknown for all three.

## Run (`roadster.cli run --project PUBLIC-01`)

- Command: `uv run --offline python -m roadster.cli run --package .private/public-run/package --project PUBLIC-01 --workspace .private/public-ws`
- Exit code: 0
- Mode: REAL
- Runtime: about 280 s wall clock (stage-by-stage timing not recorded in the run record)
- Steps: ingest, extract, ledger, engines, skeptic all `ran`

## Claims

- Total claims: 3863 (r18_nhai_schedules_a_to_d: 678; r18_nhai_technical_schedules_a_d_h: 1042; r18_nhidcl_modified_technical_schedules: 2143)
- Claims by entity type: table_row 3862; project_identity 1
- Claims by empty state: MISSING 2357; no empty state 1105; NIL 220; UNREADABLE 181
- Claims by basis: UNKNOWN 3863
- Unmapped header variants: 284 distinct, 730 occurrences

## Coverage

| Rule record | Checked | Eligible | Reviewed | Unassessed | Blocked findings | Unreadable pages | Type unconfirmed |
|---|---|---|---|---|---|---|---|
| r18_nhai_schedules_a_to_d | 45 | 45 | 0 | 0 | 0 | 0 | yes |
| r18_nhai_technical_schedules_a_d_h | 92 | 92 | 0 | 0 | 0 | 0 | yes |
| r18_nhidcl_modified_technical_schedules | 99 | 99 | 0 | 0 | 0 | 0 | yes |

Abstained pages: 0 (all 236 pages have status `read`).

## Candidates and findings

- Candidates: 0
- Findings: 0 (no verdict or severity counts to report)
- Assurance: status `unscored`, accuracy state `UNSCORED`

## Notes

- Every claim has basis UNKNOWN and every document type is OTHER, so the run produced no candidates. The engines did not get the provenance they need to raise any finding.
- Five of eight attempted public URLs did not return a PDF. Those documents are not in the run.
