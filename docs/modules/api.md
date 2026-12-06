# API module (P1/L1D)

**Purpose:** Officer-review API surface implementing C3 contract.

**Inputs:**
- Synthetic mock repository (`roadster.api.mock`) with Projects, Assets, Claims, Findings, Coverage, Rules
- Data mode: always `SYNTHETIC` (watermarked in UI)

**Outputs:**
- `GET /api/meta` — contract version + mode
- `GET /api/projects` — project list
- `POST /api/projects` / `POST /api/projects/{id}/import` / `POST /api/projects/{id}/run` — job management
- `GET /api/projects/{id}/findings` — filtered finding list
- `GET /api/findings/{id}` — finding detail
- `POST /api/findings/{id}/review` — officer review persistence
- `GET /api/evidence/{claim_id}/crop` — PNG evidence card
- `GET /api/evidence/{claim_id}/cells` — workbook cell neighbourhood
- `GET /api/projects/{id}/coverage` — coverage certificate
- `GET /api/projects/{id}/chainage-spine` — spine assets + claims
- `GET /api/projects/{id}/unmapped-headers` / `POST /.../map` — header normalisation
- `GET /api/assurance/scoreboard` — accuracy + coverage (accuracy is null until a run)
- `GET /api/rules` / `POST /api/rules/{id}/restore` — rule registry

**Validation:** every response validates against `contracts/openapi.yaml` via Pydantic models.

**Notes:**
- All findings are machine-generated for officer review (X-Roadster-Review-Notice header).
- Synthetic mode shows `SYNTHETIC` watermark on evidence crops and UI.
- Review state persists to `.private/api-data/reviews.json` across API restarts.
- TypeScript client auto-generated from OpenAPI at `ui/src/api/types.ts`.
- UI workbench at `/workbench` with filters, evidence pair, verdict + severity badges, and review actions.
- `make dev` starts API + UI dev servers.
