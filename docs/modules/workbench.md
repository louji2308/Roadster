# Workbench module (P1/L1D)

**Purpose:** Officer workbench for viewing and reviewing findings.

**URL:** `/workbench`

**Data mode:** `SYNTHETIC` (watermarked); can be switched to `REAL` via `ROADSTER_MODE`.

**Key components:**
- **Finding list** with filters by severity, verdict, rule, status, and full-text search
- **Finding detail** page showing evidence pair (two source readings side by side), verdict badge, severity badge, observation text, refutation chips, and review actions ("Not useful", "Review")
- **MACHINE-GENERATED — FOR OFFICER REVIEW** banner on every screen
- **SYNTHETIC** watermark when `mode === SYNTHETIC`
- Section bands `#dceeff` / `#ffffff` / `#cccccc`; 1px black outlines; sticker palette; pill radius 1600px; cards 20–40px

**State persistence:**
- Review decisions (e.g. "Not useful") are posted to `POST /api/findings/{id}/review` and stored in `.private/api-data/reviews.json`
- Filter state is URL-queryable and survives page reload

**Navigation:**
- Landing at `/` (Kit page with hero, marquee, sticker cluster)
- Workbench at `/workbench`
- Finding detail at `/findings/:id`

**Design tokens:** defined in `ui/src/design/tokens.ts`; consumed by kit components; no hard-coded values.

**Related modules:**
- `api` – C3 contract surface + mock store
- `extract` – PDF/PPTX/Excel extractors (future lane)
- `ledger` – claim ledger + normalisation (L1B, T1)
- `synth` – synthetic package generation (L1C, T2)
APIDOC
echo "Module docs written"
