# C5 — Design contract v1

Visual styling source: `AGENTS.md` §11. The repository's `docs/Design.md` is empty; UI
implementation may start only with these constraints until the human supplies the design
file/Figma reference.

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

Every finding/export shows `MACHINE-GENERATED — FOR OFFICER REVIEW`; synthetic mode shows
`SYNTHETIC`. Do not use NHAI/IRC logos or endorsement language. Footer disclaimer:
“Prototype; confers no right or preference in any NHAI procurement.”
