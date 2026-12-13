import type { ReactNode } from 'react';
import type { CopyMap, CutRect, Hotspot } from './TemplateSheet';
import type { WorkbenchData } from '../findingData';
import { docIdOf, formatSavedAt, NOT_RECORDED, NOT_REPORTED, reviewOfficer, shortId } from './format';
import { documentName, docTypeLabel, readableText } from '../../../api/labels';
import { STAGES } from '../../intake/intakeModel';
import { funnelOverlay, readabilityOverlay } from './overlays';
import type { DocumentCoverageRecord, Finding, PackageFile, ReviewTrailItem } from '../../../api/types';
import { isTypeUnconfirmed } from '../../intake/intakeModel';

export const PAGE_SIZE = 5;
export const ROW_Y = [583, 636, 689, 742, 795];

/** The template's decorative pill row at the top of each sheet. */
export const PILL_ROW_CUT: CutRect = { x: 0, y: 95, w: 1440, h: 55 };
/** The overview's "Where observations cluster" and "Review progress" cards, which show template placeholders only. */
export const OVERVIEW_CUTS: CutRect[] = [PILL_ROW_CUT, { x: 60, y: 1096, w: 1320, h: 260 }];
/** The page-readability card's placeholder bar is replaced by the page's own list (see documentSheet). */
export const DOCUMENT_CUTS: CutRect[] = [PILL_ROW_CUT, { x: 84, y: 896, w: 762, h: 68, fill: '#ffffff' }];
/** The "Open observation" pill sits on the next-for-review card; its card colour hides it when there is nothing to open. */
const NEXT_CARD_FILL = '#ffe1d5';
const NEXT_BUTTON_CUT: CutRect = { x: 776, y: 812, w: 260, h: 56, fill: NEXT_CARD_FILL };
export const REGISTER_CUTS: CutRect[] = [PILL_ROW_CUT];

/** Template cells of the register rows. The rows themselves are rendered from the API. */
const ROW_CELL_X = [98, 272, 791, 967, 1127];

/** Template cells of the overview's process line. */
const PROCESS_LINE_KEYS = ['88,334', '116,410', '283.33,410', '474.67,410', '666,410', '857.33,410', '1048.67,410', '1240,410'];

interface DocumentRow {
  doc: DocumentCoverageRecord;
  file: PackageFile | undefined;
  unread: number;
}

/** Each coverage document with its package file, matched by the id the run gives the file. */
function documentRowsOf(d: WorkbenchData): DocumentRow[] {
  return d.documents.map((doc) => ({
    doc,
    file: d.files.find((file) => docIdOf(file) === doc.doc_id),
    unread: new Set(doc.unreadable_pages).size,
  }));
}

function unreadCountOf(rows: DocumentRow[]): number | null {
  return rows.length === 0 ? null : rows.reduce((sum, row) => sum + row.unread, 0);
}

/**
 * Pages read, from the run overview when the API gives one (the same counts the Run overview section
 * shows); otherwise from the documents' page counts, or "not reported" unless every document has one.
 */
function pagesReadOf(rows: DocumentRow[], overview: WorkbenchData['overview']): string {
  if (overview) return String(overview.counts.pages_read);
  if (rows.length === 0) return NOT_REPORTED;
  let read = 0;
  for (const { unread, file } of rows) {
    const pages = file?.page_count;
    if (pages === null || pages === undefined || unread > pages) return NOT_REPORTED;
    read += pages - unread;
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

/** The template pill drawn for a control that has no finding behind it is covered, so no dead button is shown. */
const INSPECT_CONFLICT_CUT: CutRect = { x: 306, y: 876, w: 220, h: 60 };
const INSPECT_BASIS_CUT: CutRect = { x: 552, y: 876, w: 228, h: 60 };
const REVIEW_FIRST_CUT: CutRect = { x: 55, y: 876, w: 210, h: 60 };

export function registerSheet(
  d: WorkbenchData,
  page: number,
): { copy: CopyMap; hotspots: Hotspot[]; cuts: CutRect[] } {
  const copy: CopyMap = {};
  const hotspots: Hotspot[] = [];
  const cuts: CutRect[] = [];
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

  if (first) {
    hotspots.push({
      key: 'review-first',
      x: 63,
      y: 885,
      w: 194,
      h: 44,
      label: 'Review the first observation',
      to: `/findings/${encodeURIComponent(first.id)}`,
    });
  } else {
    cuts.push(REVIEW_FIRST_CUT);
  }

  // A control opens the finding it names, or it is not drawn: a pill that does nothing is not shown.
  if (conflict) {
    hotspots.push({
      key: 'inspect-conflict',
      x: 314,
      y: 885,
      w: 202,
      h: 44,
      label: 'Inspect edition conflict',
      to: `/findings/${encodeURIComponent(conflict.id)}`,
    });
  } else {
    cuts.push(INSPECT_CONFLICT_CUT);
  }
  if (basis) {
    hotspots.push({
      key: 'inspect-basis',
      x: 561,
      y: 885,
      w: 207,
      h: 44,
      label: 'Inspect basis difference',
      to: `/findings/${encodeURIComponent(basis.id)}`,
    });
  } else {
    cuts.push(INSPECT_BASIS_CUT);
  }

  copy['933,957'] = `${d.project.code}   /   REV ${rev}`;
  return { copy, hotspots, cuts };
}

/**
 * The most recently saved review of the run's findings, from the review trail. Reviews are ordered by
 * their saved time; a review with no recorded time ranks below any that has one. Null when no finding is reviewed.
 */
function latestReview(d: WorkbenchData): ReviewTrailItem | null {
  let latest: ReviewTrailItem | null = null;
  let latestTime = Number.NEGATIVE_INFINITY;
  for (const finding of d.all) {
    const item = d.reviews.get(finding.id);
    if (!item) continue;
    const time = item.saved_at ? Date.parse(item.saved_at) : Number.NaN;
    const rank = Number.isNaN(time) ? Number.NEGATIVE_INFINITY : time;
    if (latest === null || rank > latestTime) {
      latest = item;
      latestTime = rank;
    }
  }
  return latest;
}

/** Review statuses as the Workbench counts them: any saved status other than OPEN is reviewed. */
function reviewSummary(d: WorkbenchData): string {
  const reviewed = d.all.filter((f) => d.statusById.has(f.id));
  if (reviewed.length === 0) return 'No review has been saved for this run yet.';
  const counts = new Map<string, number>();
  for (const finding of reviewed) {
    const status = d.statusById.get(finding.id) ?? 'OPEN';
    counts.set(status, (counts.get(status) ?? 0) + 1);
  }
  const parts = [...counts].map(([status, count]) => `${count} ${reviewStatusWord(status)}`);
  const unrecorded = reviewed.filter((f) => {
    const item = d.reviews.get(f.id);
    return !item?.officer?.trim() || !item.saved_at;
  }).length;
  const note = unrecorded === 0 ? '' : ` The officer or time is ${NOT_RECORDED} for ${unrecorded}.`;
  return `${reviewed.length} of ${d.all.length} observations reviewed: ${parts.join(', ')}.${note}`;
}

/** The officer and time of the latest saved review, for the cards that name it. */
function latestReviewLine(d: WorkbenchData): string | null {
  if (!d.all.some((f) => d.statusById.has(f.id))) return null;
  const item = latestReview(d);
  return `Latest saved review: ${reviewOfficer(item?.officer)} · ${formatSavedAt(item?.saved_at)}`;
}

function reviewStatusWord(status: string): string {
  return ({ CONFIRMED: 'confirmed', FOLLOW_UP: 'follow-up', NOT_USEFUL: 'not useful', RESOLVED: 'resolved' } as Record<string, string>)[status]
    ?? status.toLowerCase().replace(/_/g, ' ');
}

export function overviewSheet(d: WorkbenchData): {
  copy: CopyMap;
  hotspots: Hotspot[];
  overlay: ReactNode;
  cuts: CutRect[];
} {
  const copy: CopyMap = {};
  const hotspots: Hotspot[] = [];
  const cuts: CutRect[] = [...OVERVIEW_CUTS];
  const rev = revisionOf(d.all);
  const total = d.all.length;
  const reviewed = d.all.filter((f) => d.statusById.has(f.id)).length;
  const confirmed = d.all.filter((f) => d.statusById.get(f.id) === 'CONFIRMED').length;
  const followUp = d.all.filter((f) => d.statusById.get(f.id) === 'FOLLOW_UP').length;
  const survived = d.all.filter((f) => f.verdict === 'CONFLICT' || f.verdict === 'INCONCLUSIVE').length;
  const checked = d.coverage.reduce((sum, record) => sum + record.checked, 0);
  const rows = documentRowsOf(d);
  const unread = unreadCountOf(rows);
  const tiers = Object.values(countBySeverity(d.all)).filter((count) => count > 0).length;
  // The next observation is the first without a saved review, in register order; a reviewed one is never offered again.
  const next = d.all.find((f) => !d.statusById.has(f.id));
  const overview = d.overview;

  copy['64,156'] = `WORKSPACE   /   ${d.project.code}   /   REV ${rev}`;
  copy['62,181'] = d.project.code;
  copy['65,257'] = `Design chainage ${d.chainage ?? NOT_REPORTED}`;
  copy['84,526'] = pagesReadOf(rows, overview);
  if (overview) {
    const pagesTotal = overview.counts.pages_read + overview.counts.pages_unread;
    const unreadPages = overview.counts.pages_unread;
    copy['87,582'] = `of ${pagesTotal} pages · ${unreadPages} ${unreadPages === 1 ? 'unread page' : 'unread pages'}`;
  } else {
    copy['87,582'] = unread === null ? NOT_REPORTED : `${unread} ${unread === 1 ? 'unread page' : 'unread pages'}`;
  }
  copy['418,526'] = pad2(total);
  copy['421,582'] = tiers === 0 ? null : `Across ${tiers} severity ${tiers === 1 ? 'tier' : 'tiers'}`;
  copy['752,526'] = `${reviewed} / ${total}`;
  copy['755,582'] = `${confirmed} confirmed · ${followUp} follow-up`;
  copy['1088,503'] = 'Page checks';
  copy['1086,526'] = String(checked);
  copy['1089,582'] = `${total} raised for review`;
  copy['641,729'] = d.candidates === null ? NOT_REPORTED : String(d.candidates);
  copy['641,765'] = String(survived);
  copy['641,801'] = String(total);
  copy['641,837'] = String(confirmed);
  if (next) {
    copy['781,712'] = { text: readableText(next.observation_text, d.docNames), width: 440 };
    copy['781,759'] = { text: next.suggested_action, width: 440 };
  } else if (total === 0) {
    copy['781,712'] = 'No observation in this run';
    copy['781,759'] = null;
  } else {
    copy['781,712'] = 'Every observation has a saved review';
    copy['781,759'] = { text: `${total} of ${total} reviewed. Open the register to read them.`, width: 440 };
  }
  const latestLine = latestReviewLine(d);
  copy['781,782'] = latestLine ? { text: latestLine, width: 440 } : null;
  // Review activity reads the saved statuses, and the officer and time of the latest review from the review trail.
  // A value the run did not keep (an older run, or an API without the trail) reads "not recorded".
  const anyReviewed = d.all.some((f) => d.statusById.has(f.id));
  const latest = latestReview(d);
  copy['102,1037'] = anyReviewed ? { text: formatSavedAt(latest?.saved_at), width: 176 } : 'none yet';
  copy['282,1037'] = anyReviewed ? { text: reviewOfficer(latest?.officer), width: 216 } : 'none yet';
  copy['512,1037'] = { text: reviewSummary(d), width: 820 };
  // The timeline names the pipeline's steps; a stored run has finished all of them. Step times are not reported.
  PROCESS_LINE_KEYS.slice(1).forEach((key, index) => {
    copy[key] = STAGES[index] ?? null;
  });
  copy[PROCESS_LINE_KEYS[0]] = { text: 'Run steps, all completed. Step times are not reported by the API.', width: 700 };
  copy['933,1409'] = `${d.project.code}   /   REV ${rev}`;

  if (next) {
    hotspots.push({
      key: 'open-observation',
      x: 790,
      y: 820,
      w: 230,
      h: 40,
      label: 'Open the next observation',
      to: `/findings/${encodeURIComponent(next.id)}`,
    });
  } else {
    // Nothing to open: the pill is covered instead of left as a button that does nothing.
    cuts.push(NEXT_BUTTON_CUT);
  }
  return {
    copy,
    hotspots,
    cuts,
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
    }
    for (const docId of new Set(finding.evidence_pair.map((anchor) => anchor.doc_id))) {
      observations.set(docId, (observations.get(docId) ?? 0) + 1);
    }
  }
  const rows = documentRowsOf(d);
  const unread = unreadCountOf(rows);
  copy['62,181'] = 'Package documents';
  copy['64,156'] = `PACKAGE   /   REVISION ${rev}`;
  const documentCount = `${rows.length} ${rows.length === 1 ? 'document' : 'documents'}`;
  const unreadText = unread === 0
    ? 'No page needs a manual read.'
    : `${unread} ${unread === 1 ? 'page needs' : 'pages need'} a manual read.`;
  copy['65,257'] = unread === null ? 'Document coverage is unavailable.' : `${documentCount}. ${unreadText}`;
  copy['90,866'] = { text: 'Unread page numbers, by document.', width: 720 };
  copy['90,977'] = null;
  const rowY = [457, 506, 555, 604, 653, 702];
  rowY.forEach((y, index) => {
    const row = rows[index];
    if (!row) {
      for (const x of [100, 397, 578, 688, 792, 899]) copy[`${x},${y}`] = null;
      if (index === 0) {
        copy['100,457'] = { text: 'not reported: the run recorded no per-document coverage, so no document is listed.', width: 1150 };
      }
      return;
    }
    const { doc, file, unread: unreadOnDocument } = row;
    const pages = file?.page_count;
    const count = observations.get(doc.doc_id) ?? 0;
    copy[`100,${y}`] = { text: file?.path ?? documentName(doc.doc_id, d.docNames), width: 280 };
    copy[`397,${y}`] = file ? (isTypeUnconfirmed(file) ? 'Not confirmed' : docTypeLabel(file.document_type)) : NOT_REPORTED;
    copy[`578,${y}`] = pages === null || pages === undefined ? NOT_REPORTED : String(pages);
    copy[`688,${y}`] = pages === null || pages === undefined || unreadOnDocument > pages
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
  // The page-readability card lists the unread pages of each document, or says why it cannot.
  const unreadLines = rows
    .filter((row) => (row.doc.unreadable_pages ?? []).length > 0)
    .map((row) => `${row.file?.path ?? documentName(row.doc.doc_id, d.docNames)}: pages ${[...new Set(row.doc.unreadable_pages ?? [])].join(', ')}`);
  const readability = rows.length === 0
    ? 'not reported: the run recorded no per-document coverage, so page readability is not known.'
    : unreadLines.length === 0
      ? 'Every page of every document was read.'
      : unreadLines.join('   ·   ');
  const overlay = readabilityOverlay(readability);
  return {
    copy,
    overlay,
    hotspots: [{ key: 'coverage', x: 925, y: 940, w: 210, h: 40, label: 'Inspect coverage', to: '/coverage' }],
  };
}
