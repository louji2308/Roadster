# C5 — Design contract v1

Visual styling constraints: `AGENTS.md` §11. Human-provided visual reference: the Roadster
Figma board at `https://www.figma.com/design/1ccH981tpH96sf0ZkH9pbI/Roadster-%C2%B7-DPR-review-workspace?node-id=5-631`
and its local export `docs/Figma Design Template.pdf`. The PDF is a visual reference, not a
pixel-perfect implementation spec. Preserve the constitution's hard rules and use the board
to guide typography, density, hierarchy, color balance, and component composition.

The Figma web page was not readable in this session. The PDF's text is encoded as Type 3
glyphs, so its exact font family cannot be identified reliably. Do not guess a font name.
Use locally bundled, license-cleared font files exposed through central font tokens; keep
font stacks replaceable without editing individual components. If a suitable display face is
not already available, use the constitution's approved local substitute until H supplies or
approves another.

## Figma reference mapping

- Warm off-white page surfaces with a dark charcoal top band/navigation and dark primary
  actions; use flat fills and fine rules to keep the page calm and legible.
- Large, heavy sans display headings on the landing/section headers; concise supporting copy.
- Dense officer screens use compact, readable sans text, tabular numerals, clear table headers,
  and stable alignment. Keep the workbench evidence-first.
- Lay out the two source readings side by side, with source anchors and the observation between
  them. Use muted pastel panels for mode, severity, and review state, always with text labels.
- Reuse a compact top navigation, consistent status chips, page-level section titles, and
  repeatable cards/tables. The reference's warm base and charcoal controls complement the
  required sticker palette; the six constitution colors remain together in the system.
- Centralize colors, spacing, type scale, radii, and control sizes as named design tokens.
  Components consume those tokens; avoid one-off values. The constitution's card-radius and
  accessibility minimums take precedence over smaller radii visible in the reference.
- The board includes photographic/illustrative assets. They are not automatically product
  assets. Any worker needing an image must first request H approval with the full description
  format in AGENTS.md §2.3.

## Required visual tokens

- Section bands: `#dceeff`, `#ffffff`, `#cccccc`.
- Six-colour sticker palette used together; all elements have 1px black outlines.
- Pills: radius `1600px`; cards: radius 20–40px; flat fills.
- No gradients, `box-shadow`, card radius below 16px, blue `#4da2ff` CTA/link, green
  `#55db9c` state colour (except decorative checkmark), remote fonts/assets, or page max-width
  below 1280px.
- Body text 14–16px, readable workbench, tabular numerals for figures. Display face only for
  landing/section banners with a sticker/ribbon cluster.
- Motion limited to marquee and button hover. AGENTS.md controls over broader motion ideas.

## Components and meaning

`PillNav`, `Button[filled|ghost]`, `Card`, `Sticker`, `Marquee`, `Ribbon`, `SeverityBadge`,
`VerdictBadge`, `EvidencePair`, `SkepticChips`, `LadderDiagram`, `StampBand`, `Watermark`.

Severity palette: CRITICAL Ember, MAJOR Sunburst, MINOR Lavender, ADVISORY Sky Wash. Verdict
palette: CONFLICT Ember, NON_COMPLIANT Ember + code icon, LEGITIMATE_DIFFERENCE Lavender,
INCONCLUSIVE Concrete Gray, AUTHORITY_CONFLICT Voltage Violet, VERIFIED decorative Mint Pop
checkmark only.

Every finding/export shows `MACHINE-GENERATED — FOR OFFICER REVIEW`; the product runs in REAL mode only (PLAN D-41). Do not use NHAI/IRC logos or endorsement language. Footer disclaimer:
“Prototype; confers no right or preference in any NHAI procurement.”
