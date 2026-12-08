# Module: ui - design system and component kit

Purpose: one sticker-on-pastel visual language for the officer workbench, with a dense,
evidence-first reading surface inside it. The UI renders API output; it never decides severity,
verdict, compliance or precedence. Contract C5 (`contracts/design.md`) and AGENTS.md 11 govern.

## Inputs / outputs

- Inputs: `contracts/design.md` (C5), AGENTS.md 11, `ui/src/design/tokens.css`.
- Outputs: built `ui/dist`, the `/kit` route, typed UI enums and token maps in
  `ui/src/design/tokens.ts`.
- Read-only consumer of C3 API responses; it has no database or model access.

## What it contains

- `ui/src/design/`: `tokens.css` (single source of truth), `kit.css`, `tokens.ts` (C1 enum mirror
  and CSS-variable token maps), `fonts.ts` (local @fontsource imports).
- `ui/src/components/kit/`: PillNav, Button, Card, Sticker set, Marquee, Ribbon,
  SeverityBadge, VerdictBadge, EvidencePair, SkepticChips, LadderDiagram, StampBand,
  Watermark, StatePanel.
- `ui/src/pages/Kit.tsx`: the `/kit` showcase, including the MACHINE-GENERATED band and the
  SYNTHETIC watermark.

## Validation logic

`tools/design_lint.py` enforces the hard bans on source: gradients, `box-shadow`, card radius
below 16px, Electric Blue as a CTA/link colour, Mint as a success/state colour (checkmark
sticker only), unitless line-height above 0.85, page max-width below 1280px, and remote
fonts/assets. `--selftest` proves each rule fires and a clean fixture stays silent; the
black-box regression tests live in `ui/tests/test_design_lint.py` and run with `pnpm test:design`.

Accessibility: visible focus ring (3px ink + 2px Sunburst), tabular numerals for figures,
text labels on every colour-coded badge, `prefers-reduced-motion` guard, and motion limited to
the marquee and button hover.

## Limits

- The `/kit` route is a showcase. On `main` the other routes include landing, intake, workbench, finding detail, coverage, accuracy, rules, spine, unmapped headers and exports. Some routes (for example `/presenter`, `/summary`, `/inspection`, `/blind-first`) are presentation screens. `/blind-first` reports "not run" because no blind-first data exists.
- `tokens.ts` mirrors contract C1 enums by hand until generated TypeScript types exist; C1
  remains authoritative.
- The Ribbon uses a flat SVG fill with an `feTurbulence` grain filter; gradients stay banned.
- Screenshots are local-only and gitignored; never publish sample-derived screenshots.
