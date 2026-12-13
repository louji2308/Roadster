import type { ReactNode } from 'react';
import type { CopyMap, CutRect, Hotspot } from './TemplateSheet';
import type { WorkbenchData } from '../findingData';
import { docIdOf, NOT_REPORTED, pageList, shortId, unreadPagesOf } from './format';
import { funnelOverlay, unreadPagesOverlay } from './overlays';
import type { DocumentCoverageRecord, Finding, PackageFile } from '../../../api/types';
import { SEVERITIES } from '../../../design/tokens';
import { isTypeUnconfirmed, typeLabel } from '../../intake/intakeModel';

export const PAGE_SIZE = 5;
export const ROW_Y = [583, 636, 689, 742, 795];

/** The template's decorative pill row at the top of each sheet. */
export const PILL_ROW_CUT: CutRect = { x: 0, y: 95, w: 1440, h: 55 };
/** The overview's "Where observations cluster" and "Review progress" cards, which show template placeholders only. */
export const OVERVIEW_CUTS: CutRect[] = [PILL_ROW_CUT, { x: 60, y: 1096, w: 1320, h: 260 }];
export const DOCUMENT_CUTS: CutRect[] = [PILL_ROW_CUT];
export const REGISTER_CUTS: CutRect[] = [PILL_ROW_CUT];

/** Template cells of the register rows. The rows themselves are rendered from the API. */
const ROW_CELL_X = [98, 272, 791, 967, 1127];

/** Template cells of the overview's process line. */
const PROCESS_LINE_KEYS = ['88,334', '116,410', '283.33,410', '474.67,410', '666,410', '857.33,410', '1048.67,410', '1240,410'];

interface DocumentRow {
  doc: DocumentCoverageRecord;
  file: PackageFile | undefined;
}

/** Each coverage document with its package file, matched by the id the run gives the file. */
function documentRowsOf(d: WorkbenchData): DocumentRow[] {
  return d.documents.map((doc) => ({ doc, file: d.files.find((file) => docIdOf(file) === doc.doc_id) }));
}

/** Unreadable pages counted per document; the rule-level page list when the run reports no documents. */
function unreadCountOf(d: WorkbenchData): number {
  if (d.documents.length === 0) return unreadPagesOf(d.coverage).length;
  return d.documents.reduce((sum, doc) => sum + (doc.unreadable_pages?.length ?? 0), 0);
}

/** Pages read across the documents, or "not reported" unless every document has a page count. */
function pagesReadOf(rows: DocumentRow[]): string {
  if (rows.length === 0) return NOT_REPORTED;
  let read = 0;
  for (const { doc, file } of rows) {
    const pages = file?.page_count;
    if (pages === null || pages === undefined) return NOT_REPORTED;
    read += pages - (doc.unreadable_pages?.length ?? 0);
  }
  return String(read);
}

export function countBySeverity(findings: Finding[]) {
  const counts = { CRITICAL: 0, MAJOR: 0, MINOR: 0, ADVISORY: 0 };
  for (const finding of findings) {
    if (finding.severity in counts) counts[finding.severity as keyof typeof counts] += 1;
  }
  return counts;
}

export function revisionOf(findings: Finding[]): string {
  return findings[0]?.evidence_pair[0]?.revision ?? NOT_REPORTED;
}

export function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

export function registerSheet(d: WorkbenchData, page: number): { copy: CopyMap; hotspots: Hotspot[] } {
  const copy: CopyMap = {};
  const hotspots: Hotspot[] = [];
  const counts = countBySeverity(d.all);
  copy['82,356'] = pad2(counts.CRITICAL);
  copy['416,356'] = pad2(counts.MAJOR);
  copy['750,356'] = pad2(counts.MINOR);
  copy['1084,356'] = pad2(counts.ADVISORY);
  copy['65,257'] = {
    text: 'Observations for officer review, in severity order. Confidence is a categorical level, not a probability.',
    width: 1150,
  };

  const rev = revisionOf(d.all);
  const shown = d.items.slice(page * PAGE_SIZE, page * PAGE_SIZE + PAGE_SIZE);
  copy['936,477'] = `SHOWING ${shown.length} OF ${d.items.length}   /   REVISION ${rev}`;
  for (const y of ROW_Y) {
    for (const x of ROW_CELL_X) copy[`${x},${y}`] = null;
  }

  const first = d.all[0];
  const conflict = d.all.find((f) => f.verdict === 'AUTHORITY_CONFLICT');
  const basis = d.all.find((f) => f.verdict === 'LEGITIMATE_DIFFERENCE');
  copy['81,896.5'] = first ? `Review ${shortId(first.id)}   →` : 'Review the first observation   →';

  hotspots.push({
    key: 'review-first',
    x: 75,
    y: 884,
    w: 230,
    h: 40,
    label: 'Review the first observation',
    to: first ? `/findings/${encodeURIComponent(first.id)}` : undefined,
    disabled: !first,
  });
  hotspots.push({
    key: 'inspect-conflict',
    x: 326,
    y: 884,
    w: 236,
    h: 40,
    label: 'Inspect edition conflict',
    to: conflict ? `/findings/${encodeURIComponent(conflict.id)}` : undefined,
    disabled: !conflict,
  });
  hotspots.push({
    key: 'inspect-basis',
    x: 573,
    y: 884,
    w: 236,
    h: 40,
    label: 'Inspect basis difference',
    to: basis ? `/findings/${encodeURIComponent(basis.id)}` : undefined,
    disabled: !basis,
  });

  copy['933,957'] = `${d.project.code}   /   REV ${rev}`;
  return { copy, hotspots };
}

export function overviewSheet(d: WorkbenchData): { copy: CopyMap; hotspots: Hotspot[]; overlay: ReactNode } {
  const copy: CopyMap = {};
  const hotspots: Hotspot[] = [];
  const rev = revisionOf(d.all);
  const total = d.all.length;
  const reviewed = d.all.filter((f) => d.statusById.has(f.id)).length;
  const confirmed = d.all.filter((f) => d.statusById.get(f.id) === 'CONFIRMED').length;
  const followUp = d.all.filter((f) => d.statusById.get(f.id) === 'FOLLOW_UP').length;
  const survived = d.all.filter((f) => f.verdict === 'CONFLICT' || f.verdict === 'INCONCLUSIVE').length;
  const checked = d.coverage.reduce((sum, record) => sum + record.checked, 0);
  const unread = unreadCountOf(d);
  const first = d.all[0];

  copy['64,156'] = `WORKSPACE   /   ${d.project.code}   /   REV ${rev}`;
  copy['62,181'] = d.project.code;
  copy['65,257'] = `Design chainage ${d.chainage ?? NOT_REPORTED}`;
  copy['84,526'] = pagesReadOf(documentRowsOf(d));
  copy['87,582'] = `${unread} ${unread === 1 ? 'unread page' : 'unread pages'}`;
  copy['418,526'] = pad2(total);
  copy['421,582'] = `Across ${SEVERITIES.length} severity tiers`;
  copy['752,526'] = `${reviewed} / ${total}`;
  copy['755,582'] = `${confirmed} confirmed · ${followUp} follow-up`;
  copy['1088,503'] = 'Page checks';
  copy['1086,526'] = String(checked);
  copy['1089,582'] = `${total} raised for review`;
  copy['641,729'] = d.candidates === null ? NOT_REPORTED : String(d.candidates);
  copy['641,765'] = String(survived);
  copy['641,801'] = String(total);
  copy['641,837'] = String(confirmed);
  copy['781,712'] = first ? { text: first.observation_text, width: 440 } : NOT_REPORTED;
  copy['781,759'] = first ? { text: first.suggested_action, width: 440 } : null;
  copy['781,782'] = null;
  copy['102,1037'] = NOT_REPORTED;
  copy['282,1037'] = NOT_REPORTED;
  copy['512,1037'] = NOT_REPORTED;
  for (const key of PROCESS_LINE_KEYS) copy[key] = null;
  copy['933,1409'] = `${d.project.code}   /   REV ${rev}`;

  hotspots.push({
    key: 'open-observation',
    x: 790,
    y: 820,
    w: 230,
    h: 40,
    label: 'Open the next observation',
    to: first ? `/findings/${encodeURIComponent(first.id)}` : undefined,
    disabled: !first,
  });
  return {
    copy,
    hotspots,
    overlay: funnelOverlay({ candidates: d.candidates, survived, raised: total, confirmed }),
  };
}

export function documentSheet(d: WorkbenchData): { copy: CopyMap; hotspots: Hotspot[]; overlay: ReactNode } {
  const copy: CopyMap = {};
  const rev = revisionOf(d.all);
  const revisions = new Map<string, string>();
  const observations = new Map<string, number>();
  for (const finding of d.all) {
    for (const anchor of finding.evidence_pair) {
      if (!revisions.has(anchor.doc_id)) revisions.set(anchor.doc_id, anchor.revision);
      observations.set(anchor.doc_id, (observations.get(anchor.doc_id) ?? 0) + 1);
    }
  }
  const rows = documentRowsOf(d);
  const unread = unreadPagesOf(d.coverage);
  copy['62,181'] = 'Package documents';
  copy['64,156'] = `PACKAGE   /   REVISION ${rev}`;
  copy['65,257'] = unread.length === 0
    ? `${rows.length} ${rows.length === 1 ? 'document' : 'documents'}. No page needs a manual read.`
    : `${rows.length} ${rows.length === 1 ? 'document' : 'documents'}. ${unread.length} ${unread.length === 1 ? 'page needs' : 'pages need'} a manual read.`;
  copy['90,866'] = null;
  copy['90,977'] = unread.length === 0
    ? 'No page is unread.'
    : `${unread.length === 1 ? 'Page' : 'Pages'} ${pageList(unread)} ${unread.length === 1 ? 'is' : 'are'} unread. Listed in Coverage.`;
  const rowY = [457, 506, 555, 604, 653, 702];
  rowY.forEach((y, index) => {
    const row = rows[index];
    if (!row) {
      for (const x of [100, 397, 578, 688, 792, 899]) copy[`${x},${y}`] = null;
      return;
    }
    const { doc, file } = row;
    const pages = file?.page_count;
    const unreadOnDocument = doc.unreadable_pages?.length ?? 0;
    const count = observations.get(doc.doc_id) ?? 0;
    copy[`100,${y}`] = file?.path ?? doc.doc_id;
    copy[`397,${y}`] = file ? (isTypeUnconfirmed(file) ? 'Not confirmed' : typeLabel(file.document_type)) : NOT_REPORTED;
    copy[`578,${y}`] = pages === null || pages === undefined ? NOT_REPORTED : String(pages);
    copy[`688,${y}`] = pages === null || pages === undefined
      ? (unreadOnDocument === 0 ? 'None unread' : `${unreadOnDocument} unread`)
      : `${pages - unreadOnDocument} of ${pages}`;
    copy[`792,${y}`] = revisions.get(doc.doc_id) ?? NOT_REPORTED;
    copy[`899,${y}`] = `${count} observation${count === 1 ? '' : 's'}`;
  });
  const header = d.headers[0];
  copy['924,870'] = header
    ? { text: `"${header.observed_header}" needs a field match.`, width: 480 }
    : 'All column headers are mapped.';
  copy['924,893'] = null;
  return {
    copy,
    hotspots: [{ key: 'coverage', x: 925, y: 940, w: 210, h: 40, label: 'Inspect coverage', to: '/coverage' }],
    overlay: unreadPagesOverlay(unread),
  };
}
