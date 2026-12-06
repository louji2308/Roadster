# Data requirements

## Retry result

Date: 2026-12-06 (IST)
Command: `bash tools/fetch_public.sh --download`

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
