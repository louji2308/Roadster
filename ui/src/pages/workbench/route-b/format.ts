import type { Claim, CoverageRecord, Finding, PackageFile, Review } from '../../../api/types';
import type { ReviewStatus } from '../../../design/tokens';

export type ReasonCode = NonNullable<Review['reason_code']>;

export const MACHINE_GENERATED_BAND = 'MACHINE-GENERATED \u2014 FOR OFFICER REVIEW';

/** Shown for any field the API does not supply. Never template copy. */
export const NOT_REPORTED = 'not reported';

/** Distinct unreadable page numbers across all coverage records, ascending. Same source as Coverage. */
export function unreadPagesOf(records: CoverageRecord[]): number[] {
  return [...new Set(records.flatMap((record) => record.unreadable_pages ?? []))].sort((a, b) => a - b);
}

export function pageList(pages: number[]): string {
  if (pages.length <= 1) return String(pages[0] ?? '');
  return `${pages.slice(0, -1).join(', ')} and ${pages[pages.length - 1]}`;
}

export const REASON_OPTIONS: { code: ReasonCode; label: string }[] = [
  { code: 'WRONG_VALUE_READ', label: 'Wrong value read' },
  { code: 'LEGIT_DIFFERENCE', label: 'Legitimate difference' },
  { code: 'WRONG_GOVERNING_SOURCE', label: 'Wrong governing source' },
  { code: 'SUPERSEDED_PROVISION', label: 'Superseded provision' },
  { code: 'DUPLICATE', label: 'Duplicate' },
  { code: 'OUT_OF_SCOPE', label: 'Out of scope' },
  { code: 'OTHER', label: 'Other' },
];

const REVIEW_LABEL: Record<ReviewStatus, string> = {
  OPEN: 'Open',
  CONFIRMED: 'Confirmed',
  FOLLOW_UP: 'Follow-up',
  NOT_USEFUL: 'Not useful',
  RESOLVED: 'Resolved',
};

export function reviewLabel(status: ReviewStatus | undefined): string {
  return status ? REVIEW_LABEL[status] : 'Open';
}

export function severityLabel(severity: string): string {
  return severity.charAt(0) + severity.slice(1).toLowerCase();
}

export function shortId(id: string): string {
  return id.slice(0, 10);
}

/** Formats a chainage in metres as km+metres, for example 1234 becomes 1+234. */
export function formatChainage(metres: string | number | null | undefined): string {
  if (metres === null || metres === undefined || metres === '') return NOT_REPORTED;
  const value = typeof metres === 'number' ? metres : Number(metres);
  if (!Number.isFinite(value)) return NOT_REPORTED;
  const whole = Math.round(Math.abs(value));
  const km = Math.floor(whole / 1000);
  const rest = String(whole % 1000).padStart(3, '0');
  return `${value < 0 ? '-' : ''}${km}+${rest}`;
}

/** "0+000 to 5+000" from the project's stored chainage limits, or null when they are not two metre values. */
export function chainageLimitsText(limits: unknown): string | null {
  if (!Array.isArray(limits) || limits.length !== 2) return null;
  const isMetres = (value: unknown): value is string | number => typeof value === 'number'
    ? Number.isFinite(value)
    : typeof value === 'string' && /^\d+(\.\d+)?$/.test(value);
  const [start, end] = limits;
  if (!isMetres(start) || !isMetres(end)) return null;
  return `${formatChainage(start)} to ${formatChainage(end)}`;
}

/** The document id the run gives a package file: its slugged stem and the first six hex digits of its SHA-256. */
export function docIdOf(file: PackageFile): string {
  const name = file.path.split('/').pop() ?? file.path;
  const stem = name.replace(/\.[^.]*$/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  return `${stem.slice(0, 32) || 'doc'}-${file.sha256.slice(0, 6)}`;
}

export function findingChainage(finding: Finding, claims: Map<string, Claim>): string {
  for (const value of finding.values) {
    const claim = claims.get(value.claim_id);
    if (claim?.chainage_m !== undefined && claim.chainage_m !== null) {
      return formatChainage(claim.chainage_m);
    }
  }
  return NOT_REPORTED;
}

export interface FindingPlace {
  label: string;
  value: string;
}

/** Where a finding sits: a chainage with its basis when a cited claim carries one, else the asset key. */
export function findingPlace(finding: Finding, claims: Map<string, Claim>): FindingPlace {
  const cited = finding.values.map((value) => claims.get(value.claim_id));
  for (const claim of cited) {
    if (claim?.chainage_m !== undefined && claim.chainage_m !== null) {
      const label = claim.basis === 'DESIGN' ? 'DESIGN CH.' : claim.basis === 'EXISTING' ? 'EXISTING CH.' : 'CH.';
      return { label, value: formatChainage(claim.chainage_m) };
    }
  }
  const asset = cited.find((claim) => claim?.entity_key)?.entity_key;
  return asset ? { label: 'ASSET', value: asset } : { label: 'CH.', value: NOT_REPORTED };
}

export function valueText(literal: string | undefined, unit: string | null | undefined): string {
  if (!literal) return NOT_REPORTED;
  return unit ? `${literal} ${unit}` : literal;
}

export function anchorText(anchor: Finding['evidence_pair'][number] | undefined): string {
  if (!anchor) return NOT_REPORTED;
  const loc = anchor.location;
  if ('page' in loc) return `p. ${loc.page}`;
  return `${loc.sheet} · ${loc.cell}`;
}

export function anchorDocument(anchor: Finding['evidence_pair'][number] | undefined): string {
  return anchor ? `${anchor.doc_id} · ${anchor.revision}` : NOT_REPORTED;
}
