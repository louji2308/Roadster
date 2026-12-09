/**
 * Typed mirror of contracts/models.py enums used by the kit.
 * Kept in sync with contract C1 (Pydantic -> UI). Additive UI-local mapping;
 * it never decides severity or verdict, only renders what the API returns.
 */
export const SEVERITIES = ['CRITICAL', 'MAJOR', 'MINOR', 'ADVISORY'] as const;
export type Severity = (typeof SEVERITIES)[number];

export const VERDICTS = [
  'CONFLICT',
  'NON_COMPLIANT',
  'LEGITIMATE_DIFFERENCE',
  'INCONCLUSIVE',
  'AUTHORITY_CONFLICT',
  'VERIFIED',
] as const;
export type Verdict = (typeof VERDICTS)[number];

export const REFUTATION_TESTS = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'] as const;
export type RefutationTest = (typeof REFUTATION_TESTS)[number];

export const REFUTATION_OUTCOMES = [
  'CLEARED',
  'DOWNGRADED',
  'RECLASSIFIED',
  'NOT_APPLICABLE',
] as const;
export type RefutationOutcome = (typeof REFUTATION_OUTCOMES)[number];

export type ReviewStatus = 'OPEN' | 'CONFIRMED' | 'NOT_USEFUL' | 'RESOLVED' | 'FOLLOW_UP';
export type DataMode = 'REAL' | 'SYNTHETIC';

export const SEVERITY_LABEL: Record<Severity, string> = {
  CRITICAL: 'CRITICAL',
  MAJOR: 'MAJOR',
  MINOR: 'MINOR',
  ADVISORY: 'ADVISORY',
};

export const VERDICT_LABEL: Record<Verdict, string> = {
  CONFLICT: 'CONFLICT',
  NON_COMPLIANT: 'NON-COMPLIANT',
  LEGITIMATE_DIFFERENCE: 'LEGITIMATE DIFFERENCE',
  INCONCLUSIVE: 'INCONCLUSIVE',
  AUTHORITY_CONFLICT: 'AUTHORITY CONFLICT',
  VERIFIED: 'VERIFIED',
};

/** Sticker tone names, cycling across the six-colour palette. */
export const STICKER_TONES = ['blue', 'mint', 'lavender', 'ember', 'sunburst', 'violet'] as const;
export type StickerTone = (typeof STICKER_TONES)[number];

export const STICKERS = [
  'road-sign',
  'bridge',
  'culvert',
  'km-stone',
  'cone',
  'magnifier',
  'checkmark',
  'scales',
] as const;
export type StickerName = (typeof STICKERS)[number];

/*
 * Typed token maps. Values are CSS variable references, not literals, so
 * tokens.css stays the single source of truth.
 */
export const COLOR_TOKENS = {
  ink: 'var(--ink)',
  paper: 'var(--paper)',
  charcoal: 'var(--charcoal)',
  bandSky: 'var(--band-sky)',
  bandWhite: 'var(--band-white)',
  bandGray: 'var(--band-gray)',
  stickerBlue: 'var(--sticker-blue)',
  stickerMint: 'var(--sticker-mint)',
  stickerLavender: 'var(--sticker-lavender)',
  stickerEmber: 'var(--sticker-ember)',
  stickerSunburst: 'var(--sticker-sunburst)',
  stickerViolet: 'var(--sticker-violet)',
} as const;

/** The template's own :root variables (docs/HTML Template.html). */
export const TEMPLATE_COLOR_TOKENS = {
  paper: 'var(--paper)',
  ink: 'var(--ink)',
  muted: 'var(--muted)',
  line: 'var(--line)',
  brown: 'var(--brown)',
  gold: 'var(--gold)',
  accent: 'var(--accent)',
  blue: 'var(--blue)',
  mint: 'var(--mint)',
} as const;

export const SPACE_TOKENS = {
  s1: 'var(--space-1)',
  s2: 'var(--space-2)',
  s3: 'var(--space-3)',
  s4: 'var(--space-4)',
  s5: 'var(--space-5)',
  s6: 'var(--space-6)',
  s7: 'var(--space-7)',
  s8: 'var(--space-8)',
  s9: 'var(--space-9)',
  s10: 'var(--space-10)',
} as const;

export const RADIUS_TOKENS = {
  cardSm: 'var(--radius-card-sm)',
  card: 'var(--radius-card)',
  cardLg: 'var(--radius-card-lg)',
  pill: 'var(--radius-pill)',
  circle: 'var(--radius-circle)',
} as const;

export const FONT_TOKENS = {
  display: 'var(--font-display)',
  body: 'var(--font-body)',
} as const;

export const TYPE_TOKENS = {
  display: 'var(--text-display)',
  displayXl: 'var(--text-display-xl)',
  h1: 'var(--text-h1)',
  h2: 'var(--text-h2)',
  h3: 'var(--text-h3)',
  body: 'var(--text-body)',
  dense: 'var(--text-dense)',
  label: 'var(--text-label)',
} as const;

export const LEADING_TOKENS = {
  display: 'var(--leading-display)',
  tight: 'var(--leading-tight)',
  body: 'var(--leading-body)',
} as const;

export const CONTROL_TOKENS = {
  height: 'var(--control-height)',
  pageMaxWidth: 'var(--page-max-width)',
} as const;
