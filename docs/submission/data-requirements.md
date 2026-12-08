# Data requirements and availability

## What we checked (6 Dec)

Status: the 6 Dec probe below was not repeated on 2026-12-08. Public documents are still not in the repository.
- Real sample: human-only (Strict Mode S). Agents never open it. Only the human runs `make sample-*` and returns structure-only numbers.
- `data/public/` (public NHAI and MoRTH documents): **does not exist**. `tools/fetch_public.sh --dry-run` lists four public sources; nothing has been downloaded.
- Public portals from this environment: the MoRTH circulars page returned a transport error; web search returned HTTP 402. **No public document is currently available to agents.**
- Synthetic seed-0 (generated, labelled by construction, `mode: SYNTHETIC`): available and reproducible.

## Hard requirements (needed to make any claim beyond the prototype)
| ID | Dataset | Quantity | Used for | Status |
|---|---|---|---|---|
| H1 | Public DPR or schedule-style PDFs with ruled tables (provenance URL, date, sha256) | ≥ 5 documents | Extraction smoke test on real layouts (no crash, coverage recorded). Not accuracy | Missing |
| H2 | Two editions of one clause (for example shoulder width), with issuing body, date, URL | ≥ 2 editions | AUTHORITY_CONFLICT demo; rule cards stay provenance C without it | Missing (placeholders only) |
| H3 | Synthetic seed-0 with injected defects and hard negatives | 23 defects, 7 hard negatives | Recall and precision with Wilson intervals, labelled SYNTHETIC | Available |
| H4 | Human run of `make sample-run` on the real sample (structure-only output) | 1 run | The only real-data validation | Pending (human) |

## Optional (improves quality, not required to submit)
| ID | Dataset | Quantity | Used for |
|---|---|---|---|
| O1 | More public DPR PDFs | 20 | Layout variety |
| O2 | Hand-labelled header strings from public tables | ≥ 50 | Header normaliser precision |
| O3 | Public schedule of rates (R18) | 1 | Unit-rate cross-check |
| O4 | Drawing PDFs with callouts | ≥ 5 | Drawing-lite extraction (V0) |
| O5 | Extra clause editions | ≥ 5 | More AUTHORITY_CONFLICT coverage |

## Rules
- Public documents go to `data/public/` (gitignored) with checksums. They are never committed.
- Any accuracy figure states its dataset and mode. Synthetic results are never presented as real.
- No rule card value without a source (URL, page, date). Otherwise provenance C, ADVISORY only.

## Retry plan
- Re-run `tools/fetch_public.sh --download` from a network-capable environment when available. Record the result in this file.
- If H1 and H2 remain missing at submission, the limitations document states it, and accuracy stays synthetic-only.



## Retry result (6 Dec)

Outcome: no public file was downloaded. The script's download step is manual per source (it prints a notice and fetches nothing), and no confirmed file URLs exist in the manifest. `data/public/` is empty. Zero files, zero sha256 values.

Reachability probe (HTTP HEAD, one attempt per URL, PowerShell client):

| Source | Manifest item | Reachable | HTTP status / error | Files downloaded | sha256 |
|---|---|---|---|---|---|
| NHAI public portal | RQ-05 R18 schedule of rates | yes | 200 (`https://nhai.gov.in/`) | 0 | n/a |
| MoRTH circulars | RQ-05 R21/R22 | no | timeout (`https://morth.nic.in/circulars`) | 0 | n/a |
| MoRTH DPR RFP | RQ-05 R9 | no | timeout (`https://morth.nic.in/`) | 0 | n/a |
| MoRTH circulars (rule cards) | RQ-06 IRC/MoRTH public circulars | no | timeout (`https://morth.nic.in/circulars`) | 0 | n/a |

Summary: NHAI portal reachable at the root only; no document was fetched. Both MoRTH hosts timed out. No sample content was accessed.

Next step: confirm exact public document URLs for R18, R21/R22 and R9 before any download; record URL and date in `registry/sources.md`.
