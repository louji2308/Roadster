# P0 / L0B — UI scaffold & tokens · worker report

Worker: opencode, tier T2 (lane was also **SWEEPER** for P0) · branch `p0/L0B-ui-scaffold`
· PR [#2](https://github.com/louji2308/Roadster/pull/2) · 4 commits (`986f818`, `a924d49`,
`e562052`, `1339702`) · status: **lane complete, awaiting V**.

> Provenance: compiled by the L0A worker from L0B's own recorded artifacts — its lane todo,
> P0 progress log, PR #2 description and the branch tree. L0B authored the work; if any
> detail below misstates it, L0B or O should correct this file rather than trust it.

## 1. What the lane had to deliver

From the P0 plan, L0B builds the officer-workbench design system against `DESIGN.md` and
contract C5, and the linter that enforces the hard bans. It carried no product logic: kit
components, design tokens, and a `/kit` route to inspect them.

## 2. Delivered

- **Scaffold** — Vite + React 18 + TypeScript + Tailwind v4 under `ui/` (32 tracked files),
  with `index.html`, `vite.config.ts`, `tsconfig.json`, `package.json`.
- **Design tokens** — `ui/src/design/tokens.css` and `tokens.ts` export COLOR/SPACE/RADIUS/
  FONT/TYPE/LEADING/CONTROL maps as CSS-variable references, so components never hard-code a
  hex value. Tailwind v4 `@theme` bridges tokens into utilities (`.bg-band-sky` is proven in
  the built CSS).
- **Local fonts** — Antonio (display) and Inter (body) bundled via `@fontsource`; no CDN or
  network font URL anywhere in `ui/`.
- **Component kit** — `PillNav`, `Button[filled|ghost]`, `Card`, `StampBand`, `Watermark`,
  `Marquee`, `Ribbon` (flat fill + grain filter, no gradient), `Badges` (severity + verdict,
  each with a text label), `EvidencePair`, `SkepticChips`, `LadderDiagram`, `StatePanel`,
  and a flat SVG sticker set (road sign, bridge, culvert, km-stone, cone, magnifier,
  checkmark, scales) cycling the six-colour palette.
- **`/kit` route** — every component rendered with its states, the persistent
  MACHINE-GENERATED — FOR OFFICER REVIEW band and the SYNTHETIC watermark.
- **`tools/design_lint.py`** — enforces all 8 hard bans from AGENTS §11: gradients,
  `box-shadow`, card radius < 16px, blue `#4da2ff` as CTA/link, green `#55db9c` as a
  state colour, Lateral line-height > 0.85, page max-width < 1280px, remote/CDN fonts.
  `--selftest` seeds one violation per rule.
- **Accessibility and motion** — 3px ink + 2px Sunburst focus ring, tabular numerals on
  figures, `prefers-reduced-motion` guard, aria labels on interactive kit pieces.
- **Docs** — `docs/modules/ui.md` (purpose, inputs/outputs, validation, limits).

## 3. Verification reported by the lane

| Command | Result |
|---|---|
| `pnpm --dir ui build` (`tsc --noEmit` + `vite build`) | pass |
| `python tools/design_lint.py ui` | clean over 24 files |
| `python tools/design_lint.py --selftest` | PASS, 8 rules |
| seeded violation fixture | exits 1, reports the R1–R8 hits |
| `pnpm --dir ui test:design` | 3 black-box linter tests in `ui/tests/` pass |
| `pnpm --dir ui screenshot` | writes `ui/screenshots/kit.png` (gitignored) |

Lane todo: 23/23 items `[x]`.

## 4. Decisions taken inside the lane

1. **pnpm allowlist for 10 and 11** — build scripts restricted rather than trusting the
   package postinstall surface.
2. **Linter tests live in `ui/tests/`, not `tests/`** — `tests/**` is L0A's owned path, so
   L0B kept its tests inside its own lane instead of reaching across.
3. **`docs/modules/ui.md`** added under the shared module-doc path (DoD requirement).
4. **Licences were handed off, not edited** — `LICENSES.csv` is L0A's file; L0B reported its
   dependencies for inclusion rather than touching the lane boundary.
5. **Sweeper duty** — L0B triaged the P0 residual backlog and reported O-owned and
   Human-gated items upward instead of acting on them.

## 5. Gaps and follow-ups

- Only `/kit` exists; the workbench screens (findings, evidence, accuracy card) are later
  lanes.
- The verdict/severity enums in `ui/src/design/tokens.ts` are a **hand-synced mirror** of
  contract C1 until generated TS types exist — drift risk to close in a later phase.
- The screenshot path needs a local Chrome and its artifact stays gitignored, so the image is
  not reviewable from git.
- Fresh-clone rehearsal was not run by L0B; V's gate should include `pnpm install && pnpm build`
  from a clean checkout.

## 6. Compliance notes

Design work only: no sample content, no sample-derived imagery, no new image assets were
sourced or generated (any would have needed Human direction first per AGENTS §2.3). No
contract file was edited; C5 and `contracts/design.md` were read as inputs.
