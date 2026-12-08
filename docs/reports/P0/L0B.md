Historical record. For current facts see docs/CURRENT-STATE.md.

# P0 / L0B — UI scaffold & tokens · worker report

Worker: opencode (DeepSeek V4.1 Flash), tier T2 · lane also **SWEEPER** for P0
· branch `p0/L0B-ui-scaffold` · PR [#2](https://github.com/louji2308/Roadster/pull/2)
· claim ref `claim/P0-L0B` · commits `986f818`, `a924d49`, `e562052`, `1339702`
· status: **lane complete, awaiting V**.

> This file replaces the placeholder that the L0A worker compiled from L0B's artifacts
> (the placeholder itself invited this correction). Everything below is written by the
> lane that did the work and is backed by the commands in section 3.

## 1. What the lane had to deliver

From the P0 plan, L0B builds the officer-workbench design system against `DESIGN.md` and
contract C5, plus the linter that enforces the AGENTS §11 hard bans. MUST: React/Vite/TS/
Tailwind scaffold, token-driven UI, local fonts, component kit, design lint that rejects
seeded violations. SHOULD: a kit screenshot. COULD: constitution-safe motion only.

The lane carries no product logic. It renders; it never decides severity, verdict,
compliance or precedence.

## 2. Delivered

### Scaffold
- Vite 7.3.8 + React 18.3.1 + TypeScript 5.9.3 + Tailwind v4.3.5 under `ui/` — 32 tracked
  files, `index.html`, `vite.config.ts`, `tsconfig.json`, `package.json`, committed
  `pnpm-lock.yaml`.
- `ui/pnpm-workspace.yaml` allows the esbuild build script under both pnpm 10
  (`onlyBuiltDependencies`) and pnpm 11 (`allowBuilds`), so the same checkout installs on
  either. No other postinstall script is trusted.

### Design tokens
- `ui/src/design/tokens.css` is the single source of truth: ink/paper, the three section
  bands (`#dceeff`, `#ffffff`, `#cccccc`), the six sticker colours, type scale, spacing,
  radii (20/28/40px cards, 1600px pills), control height, page max-width 1440px, focus ring.
- `ui/src/design/tokens.ts` exports typed `COLOR`, `SPACE`, `RADIUS`, `FONT`, `TYPE`,
  `LEADING` and `CONTROL` maps as CSS-variable references, so TypeScript never hard-codes a
  hex value. It also mirrors the C1 `Verdict`, `Severity` and refutation enums for rendering.
- Tailwind v4 `@theme` bridges the same tokens into utilities; `/kit` renders `bg-band-sky`
  and the built CSS contains `.bg-band-sky{background-color:var(--color-band-sky)}`.

### Fonts
Antonio (display) and Inter (body) bundled locally via `@fontsource/*` latin subsets.
No CDN, no network font fetch, no remote asset anywhere in `ui/`.

### Component kit (`ui/src/components/kit/`, 14 files)
`PillNav`, `Button[filled|ghost]`, `Card`, `StampBand`, `Watermark`, `Marquee`, `Ribbon`
(flat SVG fill plus `feTurbulence` grain, no gradient), `SeverityBadge`, `VerdictBadge`
(each with a text label, never colour alone), `EvidencePair`, `SkepticChips`,
`LadderDiagram`, `StatePanel`, and a flat SVG sticker set: road sign, bridge, culvert,
km-stone, cone, magnifier, checkmark (the only mint element), scales.

### `/kit` route
Every component with its states, the persistent **MACHINE-GENERATED — FOR OFFICER REVIEW**
band, and the **SYNTHETIC** watermark. Accessible focus ring (3px ink outline + 2px Sunburst
inner, done with a pseudo-element because `box-shadow` is banned), tabular numerals on
figures, aria labels on interactive pieces, and motion limited to the marquee and button
hover under a `prefers-reduced-motion` guard.

### Enforcement and docs
- `tools/design_lint.py` — 8 rules: gradient, `box-shadow`, card radius < 16px, Electric
  Blue as CTA/link, Mint as a state colour, unitless line-height > 0.85, page max-width
  < 1280px, remote fonts/assets. Exit 0/1, `--selftest` seeds one violation per rule.
- `ui/tests/test_design_lint.py` — 3 black-box tests (selftest, seeded rejection, clean
  fixture silent).
- `docs/modules/ui.md` — purpose, inputs/outputs, validation logic, limits.
- `ui/README.md` — commands, structure, limits.

## 3. Verification evidence (measured, not asserted)

| Command | Result |
|---|---|
| `pnpm --dir ui build` (`tsc --noEmit` + `vite build`) | pass, 2.1 s |
| `pnpm --dir ui typecheck` | clean |
| `pnpm --dir ui test:design` | **3 passed** |
| `python tools/design_lint.py ui` | clean, **24 files** scanned |
| `python tools/design_lint.py --selftest` | PASS, **8 rules**, clean fixture silent |
| seeded violation fixture in `ui/src/design/` | exit 1, reports R1–R8 hits correctly |
| built CSS contains `.bg-band-sky` from `@theme` | yes |
| `pnpm --dir ui screenshot` | writes `ui/screenshots/kit.png` (gitignored, local Chrome) |
| ruff (E,F,I,UP,B,SIM,RUF, default line length) + mypy on linter and tests | clean, zero errors |
| **fresh clone → `pnpm install` → `pnpm build` → lint → tests** | **all pass, exit 0** |

Lane todo: 24/24 items `[x]`.

## 4. Decisions taken inside the lane

1. **Tokens as CSS variables, consumed by TypeScript maps** rather than duplicated literals,
   so a palette change touches one file.
2. **Linter tests live in `ui/tests/`** — `tests/**` is L0A's owned path after O's re-plan,
   so the lane kept its tests inside its own ownership instead of reaching across.
3. **`docs/modules/ui.md`** added under the shared module-doc path, which the Definition of
   Done requires (the earlier `ui/README.md` alone was not the DoD path).
4. **`LICENSES.csv` was not edited** — it is L0A's file. The dependency licence set was
   reported to O for inclusion: MIT (react, react-dom, react-router-dom, vite, tailwindcss,
   `@tailwindcss/vite`, `@vitejs/plugin-react`), Apache-2.0 (typescript, playwright-core),
   OFL-1.1 (fontsource antonio/inter). Transitive lightningcss is MPL-2.0 and build-only;
   no copyleft links into the shipped bundle. The npm and font rows are O's to add.
5. **Screenshot artifact stays gitignored**; the script drives a local Chrome through
   `playwright-core` and fails loudly if the preview server never answers.
6. **Sweeper duty** — the P0 residual backlog was triaged and O-owned / Human-gated items
   were reported upward rather than acted on across lanes.

## 5. Corrections made after self-audit

The first PR revision overstated completion. The lane self-audited against its own todo
criteria and fixed six things before asking V to look:

| Claimed | Was actually true | Now |
|---|---|---|
| Typed token maps | `tokens.ts` held enums only | `COLOR/SPACE/RADIUS/FONT/TYPE/LEADING/CONTROL` maps exported |
| Tailwind v4 theme | `@theme` defined, no utility proven | `bg-band-sky` rendered in `/kit` and present in built CSS |
| Focus ring | 3px ink outline only | 3px ink + 2px Sunburst inner via `::after` |
| Module doc | only `ui/README.md` | `docs/modules/ui.md` at the DoD path |
| Tests for new logic | only the linter's `--selftest` | 3 pytest tests, moved to `ui/tests/` to respect lane scope |
| Sweeper duty | not performed | residual backlog triaged and reported to O |

For the record: the original revision was marked complete prematurely. That was a defect in
this lane's self-reporting, not in the code, and it is the reason this section exists.

## 6. Gaps and follow-ups

- Only `/kit` exists. The workbench screens (findings, evidence, accuracy card, coverage
  certificate) arrive in later lanes; the kit is what they will be built from.
- `ui/src/design/tokens.ts` mirrors contract C1 enums **by hand** until generated TypeScript
  types exist. Drift risk to close when the contract codegen lands.
- The screenshot is local-only, so an image is not reviewable from git; that is intentional
  under Strict Mode S.
- `Ribbon` depends on an SVG grain filter. The constitution permits it and the linter only
  bans gradients, but a browser that disables SVG filters degrades to a flat blue sticker —
  acceptable, not ideal.
- Nothing in P0 exercises the kit against real API payloads; the first integration proof is
  a P1 lane.

## 7. Compliance notes

Design work only. No sample content was opened, printed, summarised or derived from; nothing
here is sample-derived. No new image assets were sourced or generated — any would have
required Human direction first under AGENTS §2.3. No contract or policy file was edited:
C5 and `contracts/design.md` were read as inputs. No private path was staged, and UI bundles
fonts locally with no runtime network call.
