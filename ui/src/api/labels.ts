/**
 * Readable names for the raw enums, identifiers and numbers the API returns. Every screen takes its
 * wording from here, so a document type, page class, claim or basis reads the same everywhere.
 * Nothing here decides a value: it only names what the run recorded.
 */
import type { Claim } from './types';

/** Shown wherever the API does not supply a value. */
export const NOT_REPORTED = 'not reported';

const DOC_TYPE_LABEL: Record<string, string> = {
  REPORT: 'DPR report',
  SCHEDULE_A: 'Schedule A',
  SCHEDULE_B: 'Schedule B',
  SCHEDULE_C: 'Schedule C',
  SCHEDULE_D: 'Schedule D',
  SCHEDULE_SET: 'Schedule set',
  TCS_SCHEDULE: 'TCS schedule',
  DRAWING: 'Drawing',
  CURVE_WORKBOOK: 'Curve workbook',
  COST_WORKBOOK: 'Cost workbook',
  KMZ: 'KMZ',
  SLIDES: 'Slides',
  OTHER: 'Other (type not confirmed)',
};

/** "Cost workbook" for COST_WORKBOOK; the value as sent for a type this build does not know. */
export function docTypeLabel(type: string | null | undefined): string {
  if (!type || type === NOT_REPORTED) return NOT_REPORTED;
  return DOC_TYPE_LABEL[type] ?? humanize(type);
}

const PAGE_CLASS_LABEL: Record<string, string> = {
  DIGITAL_TEXT: 'Digital text',
  SCANNED: 'Scanned',
  HYBRID_OCR: 'Scanned with text layer',
  VECTOR_DRAWING: 'Vector drawing',
  RASTER_DRAWING: 'Raster drawing',
  BROKEN_FONT: 'Broken font',
  PHOTO: 'Photo',
  BLANK: 'Blank',
  CORRUPT: 'Corrupt',
  ENCRYPTED: 'Encrypted',
  NOT_READ: 'Not read',
  UNKNOWN: 'Unclassified',
};

export function pageClassLabel(pageClass: string | null | undefined): string {
  if (!pageClass) return NOT_REPORTED;
  return PAGE_CLASS_LABEL[pageClass] ?? humanize(pageClass);
}

const BASIS_LABEL: Record<string, string> = {
  DESIGN: 'Design',
  EXISTING: 'Existing',
  UNKNOWN: 'not stated',
};

/** The basis a claim states; UNKNOWN reads "not stated", because the document did not say. */
export function basisLabel(basis: string | null | undefined): string {
  if (!basis) return NOT_REPORTED;
  return BASIS_LABEL[basis] ?? humanize(basis);
}

/** "boq_amount" -> "Boq amount" is not enough for known words; acronyms and units are fixed here. */
const WORDS: Record<string, string> = { boq: 'BOQ', tcs: 'TCS', kmz: 'KMZ', km: 'km', m: 'm' };

/** A plain label for a raw identifier: underscores and hyphens become spaces, the first letter is capital. */
export function humanize(raw: string): string {
  const words = raw.replace(/[_-]+/g, ' ').trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) return '';
  const text = words.map((word) => WORDS[word] ?? word).join(' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const ATTRIBUTE_LABEL: Record<string, string> = {
  boq_amount: 'Amount',
  boq_quantity: 'Quantity',
  boq_rate: 'Rate',
  start_m: 'Start chainage',
  end_m: 'End chainage',
  length_km: 'Stated length',
  chainage_limits: 'Declared chainage span',
  span_m: 'Span (m)',
  chainage: 'Chainage',
};

/** The field name of a claim as an officer reads it, for example "Quantity" for boq_quantity. */
export function attributeLabel(attribute: string | null | undefined): string {
  if (!attribute) return NOT_REPORTED;
  return ATTRIBUTE_LABEL[attribute] ?? humanize(attribute);
}

/** Roles of a calculation's operands: a stated value first, then the inputs it is recomputed from. */
const ROLE_LABEL: Record<string, string> = {
  boq_amount: 'Stated amount',
  boq_quantity: 'Quantity',
  boq_rate: 'Rate',
  start_m: 'Start chainage',
  end_m: 'End chainage',
  length_km: 'Stated length',
  chainage_limits: 'Declared chainage span',
};

/** The label of one operand of a calculation; without a role it is "Source A", "Source B", and so on. */
export function operandLabel(claim: Claim | undefined, index: number): string {
  const role = claim ? ROLE_LABEL[claim.attribute] : undefined;
  return role ?? sourceLabel(index);
}

/** "Source A", "Source B", "Source C": each value of a plain comparison gets its own letter. */
export function sourceLabel(index: number): string {
  return `Source ${String.fromCharCode(65 + (index % 26))}`;
}

const LOCAL_PREFIX = 'local:';
const DOC_HASH = /-[0-9a-f]{6}$/;

export function isDocumentLocal(key: string): boolean {
  return key.startsWith(LOCAL_PREFIX);
}

/** The document an id names, without its trailing hash: "cost" for "cost-6c6a47". */
export function documentStem(docId: string): string {
  return docId.replace(DOC_HASH, '') || docId;
}

/**
 * A readable name for an entity key. A shared key ("BR-02") already is one. A document-local key
 * ("local:cost-6c6a47#p1#t0#r1") reads as the document, then the page, table and row it points at
 * (spreadsheet numbering: the header row is row 1). The same rule runs in roadster/ledger/keys.py.
 */
export function entityLabel(key: string | null | undefined, docNames?: ReadonlyMap<string, string>): string {
  if (!key) return NOT_REPORTED;
  // A snake_case key ("project_length_km") is an internal name, not a structure code like BR-02.
  if (!isDocumentLocal(key)) return /^[a-z][a-z0-9]*(?:_[a-z0-9]+)+$/.test(key) ? humanize(key) : key;
  const [docId, ...scope] = key.slice(LOCAL_PREFIX.length).split('#');
  const parts: string[] = [];
  for (const token of scope) {
    const page = /^p(\d+)$/.exec(token);
    const table = /^t(\d+)$/.exec(token);
    const row = /^r(\d+)$/.exec(token);
    const mark = /^placemark(\d+)$/.exec(token);
    if (page) parts.push(`page ${Number(page[1])}`);
    else if (table) parts.push(`table ${Number(table[1]) + 1}`);
    else if (row) parts.push(`row ${Number(row[1]) + 1}`);
    else if (mark) parts.push(`placemark ${Number(mark[1]) + 1}`);
  }
  const name = docNames?.get(docId) ?? documentStem(docId);
  return parts.length > 0 ? `${name} (${parts.join(', ')})` : name;
}

/** A readable name for one claim: its entity and its field, for example "cost.xlsx (page 1, table 1, row 2) Amount". */
export function claimLabel(claim: Claim | undefined, docNames?: ReadonlyMap<string, string>): string {
  if (!claim) return NOT_REPORTED;
  return `${entityLabel(claim.entity_key, docNames)} ${attributeLabel(claim.attribute)}`.trim();
}

/** Document id to file name, from the run overview's document rows. */
export function documentNames(documents: readonly { doc_id: string; label: string }[] | null | undefined): Map<string, string> {
  return new Map((documents ?? []).map((document) => [document.doc_id, document.label]));
}

/** A document id as the file name the run recorded for it; the id itself when no name is known. */
export function documentName(docId: string | null | undefined, docNames?: ReadonlyMap<string, string>): string {
  if (!docId) return NOT_REPORTED;
  return docNames?.get(docId) ?? docId;
}

/**
 * Server text with document ids and raw local keys replaced by readable names. Findings stored by an
 * older run carry those ids in their wording; this keeps every screen readable without editing the record.
 */
export function readableText(text: string, docNames?: ReadonlyMap<string, string>): string {
  let out = text.replace(/local:[A-Za-z0-9._-]+(?:#[^\s;,)]+)*/g, (key) => entityLabel(key, docNames));
  if (docNames) {
    const longestFirst = [...docNames].sort((a, b) => b[0].length - a[0].length);
    for (const [docId, name] of longestFirst) {
      if (out.includes(docId)) out = out.split(docId).join(name);
    }
  }
  return out;
}

/** One coordinate of a recorded box, rounded for display (the record keeps the extractor's full value). */
export function roundCoordinate(value: number): string {
  if (!Number.isFinite(value)) return NOT_REPORTED;
  return (Math.round(value * 100) / 100).toFixed(2);
}

/** "62.48, 701.30, 90.12, 712.00" for a recorded box. */
export function boxText(box: readonly number[]): string {
  return box.map(roundCoordinate).join(', ');
}
