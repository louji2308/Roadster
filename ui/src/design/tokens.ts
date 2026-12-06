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
