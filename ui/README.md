# Roadster UI - design system and component kit (scaffold from P0/L0B; routes as of 2026-12-08)

Purpose: give every later screen one sticker-on-pastel visual language with an evidence-first,
officer-readable workbench inside it. This module owns the `ui/**` scaffold, the central design
tokens, the component kit and `tools/design_lint.py`. It renders what the API returns; it never
decides severity, verdict or precedence.

## Commands

```bash
cd ui
pnpm install
pnpm build        # tsc --noEmit && vite build
pnpm typecheck
pnpm lint:design  # python ../tools/design_lint.py .
pnpm test:design  # black-box tests for tools/design_lint.py
pnpm screenshot   # writes screenshots/kit.png locally (gitignored, needs Chrome)
```

`python tools/design_lint.py --selftest` (repo root) proves each ban is detected and that a
clean fixture stays silent.

## Inputs / outputs

- Inputs: contract C5 (`contracts/design.md`), AGENTS.md 11, `design/tokens.css`.
- Outputs: a built `ui/dist` bundle, the `/kit` route showing every component, and typed UI
  enums (`design/tokens.ts`) mirrored from contract C1 for rendering only.

## Structure

```
ui/src/design/       tokens.css (source of truth), kit.css, tokens.ts (enums), fonts.ts
ui/src/components/kit/  PillNav, Button, Card, Sticker, Marquee, Ribbon, Severity/VerdictBadge,
                        EvidencePair, SkepticChips, LadderDiagram, StampBand, Watermark, StatePanel
ui/src/pages/Kit.tsx  the /kit showcase
ui/scripts/           screenshot.mjs (playwright-core + local Chrome)
```

## Validation rules

- Tokens only: colours, spacing, type scale, radii and control heights come from
  `design/tokens.css`; components do not set one-off values.
- Hard bans enforced by `tools/design_lint.py`: gradients, `box-shadow`, card radius < 16px,
  Electric Blue as a CTA/link colour, Mint as a success/state colour (checkmark sticker only),
  unitless line-height above 0.85, page max-width below 1280px, remote fonts/assets.
- Pills use `1600px`; cards use 20-40px; every element has a 1px ink outline; fills are flat.
- Fonts are bundled locally through `@fontsource/antonio` (display) and
  `@fontsource/inter` (body); no CDN fonts or assets.
- Motion is limited to the marquee and button hover, and both respect
  `prefers-reduced-motion`.
- Every finding/export surface must render `StampBand`; synthetic mode must render
  `Watermark` (`mode="SYNTHETIC"`).

## Limits

- The `/kit` route is the component showcase. The product routes (intake, workbench, finding detail,
  coverage, accuracy, rules, spine, unmapped headers, exports) are on `main`; see `ui/src/pages/`.
  `/blind-first` is a placeholder that reports "not run".
- `tokens.ts` mirrors contract enums by hand until generated types exist; treat contract C1
  as authoritative.
- `Ribbon` uses a flat SVG fill plus an `feTurbulence` grain filter. The constitution allows
  the grain filter; gradients remain banned.
- Screenshots are local-only and gitignored. Do not publish screenshots of sample-derived runs.
