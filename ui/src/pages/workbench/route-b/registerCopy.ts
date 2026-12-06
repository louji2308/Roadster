import type { ReactNode } from 'react';
import type { CopyMap, Hotspot } from './TemplateSheet';
import { TEMPLATE_SHEETS } from './templateSheets';
import type { WorkbenchData } from '../findingData';
import { findingChainage, formatChainage, pageList, reviewLabel, severityLabel, shortId, unreadPagesOf } from './format';
import { funnelOverlay, unreadPagesOverlay } from './overlays';
import type { Finding } from '../../../api/types';

export const PAGE_SIZE = 5;
export const ROW_Y = [583, 636, 689, 742, 795];

export function templateText(sheet: number, key: string): string {
  const span = TEMPLATE_SHEETS[sheet].spans.find((s) => `${s[0]},${s[1]}` === key);
  return span ? span[8] : '';
}

export function countBySeverity(findings: Finding[]) {
  const counts = { CRITICAL: 0, MAJOR: 0, MINOR: 0, ADVISORY: 0 };
  for (const finding of findings) {
    if (finding.severity in counts) counts[finding.severity as keyof typeof counts] += 1;
  }
  return counts;
}

export function revisionOf(findings: Finding[]): string {
  return findings[0]?.evidence_pair[0]?.revision ?? '—';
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

  const rev = revisionOf(d.all);
  const shown = d.items.slice(page * PAGE_SIZE, page * PAGE_SIZE + PAGE_SIZE);
  copy['936,477'] = `SHOWING ${shown.length} OF ${d.items.length}   /   REVISION ${rev}`;

  ROW_Y.forEach((y, index) => {
    const finding = shown[index];
    if (!finding) {
      for (const x of [98, 272, 791, 967, 1127]) copy[`${x},${y}`] = null;
      return;
    }
    copy[`98,${y}`] = { text: shortId(finding.id), family: 'IBM Plex Mono', weight: 500 };
    copy[`272,${y}`] = { text: finding.observation_text, width: 490 };
    copy[`791,${y}`] = findingChainage(finding, d.claimsById);
    copy[`967,${y}`] = { text: severityLabel(finding.severity), family: 'IBM Plex Mono', weight: 500 };
    copy[`1127,${y}`] = {
      text: reviewLabel(d.statusById.get(finding.id)),
      width: 120,
      family: 'IBM Plex Mono',
      weight: 500,
    };
  });

  const first = d.all[0];
  const conflict = d.all.find((f) => f.verdict === 'AUTHORITY_CONFLICT');
  const basis = d.all.find((f) => f.verdict === 'LEGITIMATE_DIFFERENCE');
  copy['81,896.5'] = templateText(10, '81,896.5').replace('OBS-0173', first ? shortId(first.id) : '—');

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

  copy['933,957'] = `${d.project.code}   /   REV ${rev}   /   SHEET 10`;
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
  const survived = d.all.filter(
    (f) => (f.verdict === 'CONFLICT' || f.verdict === 'INCONCLUSIVE') && f.severity !== 'ADVISORY',
  ).length;
  const checked = d.coverage.reduce((sum, record) => sum + record.checked, 0);
  const unread = unreadPagesOf(d.coverage).length;
  const range = d.chainageRange;
  const first = d.all[0];

  copy['64,156'] = `WORKSPACE   /   ${d.project.code}   /   REV ${rev}`;
  copy['62,181'] = d.project.code;
  copy['65,257'] = range
    ? `Design chainage ${formatChainage(range.min)}–${formatChainage(range.max)}`
    : 'Design chainage not reported by the API';
  copy['84,526'] = '—';
  copy['87,582'] = `${unread} ${unread === 1 ? 'unread page' : 'unread pages'}`;
  copy['418,526'] = pad2(total);
  copy['752,526'] = `${reviewed} / ${total}`;
  copy['755,582'] = `${confirmed} confirmed · ${followUp} follow-up`;
  copy['1086,526'] = String(checked);
  copy['1089,582'] = `${total} raised for review`;
  copy['641,729'] = d.candidates === null ? '—' : String(d.candidates);
  copy['641,765'] = String(survived);
  copy['641,801'] = String(total);
  copy['641,837'] = String(confirmed);
  copy['781,712'] = first ? { text: first.observation_text, width: 440 } : '—';
  copy['781,759'] = first ? { text: first.suggested_action, width: 440 } : null;
  copy['781,782'] = null;
  copy['102,1037'] = '—';
  copy['282,1037'] = '—';
  copy['512,1037'] = '—';
  for (const key of ['275,1242', '371,1242', '275,1278', '371,1278', '275,1314', '371,1314', '467,1242', '467,1278', '467,1314', '563,1242', '563,1278', '563,1314']) {
    copy[key] = '—';
  }
  copy['1180,1187'] = `${total} open at intake`;
  copy['1217,1246'] = `${reviewed} reviewed`;
  copy['761,1310'] = `${reviewed} decisions are recorded against ${total} raised observations.`;
  copy['933,1409'] = `${d.project.code}   /   REV ${rev}   /   SHEET 08`;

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
  const docs = new Map<string, { revision: string; count: number }>();
  for (const finding of d.all) {
    for (const anchor of finding.evidence_pair) {
      const entry = docs.get(anchor.doc_id) ?? { revision: anchor.revision, count: 0 };
      entry.count += 1;
      docs.set(anchor.doc_id, entry);
    }
  }
  const rows = [...docs.entries()].slice(0, 6);
  const unread = unreadPagesOf(d.coverage);
  copy['64,156'] = `PACKAGE   /   REVISION ${rev}`;
  copy['65,257'] = unread.length === 0
    ? `${docs.size} documents. No page needs a manual read.`
    : `${docs.size} documents. ${unread.length} ${unread.length === 1 ? 'page needs' : 'pages need'} a manual read.`;
  copy['90,977'] = unread.length === 0
    ? 'No page is unread.'
    : `${unread.length === 1 ? 'Page' : 'Pages'} ${pageList(unread)} ${unread.length === 1 ? 'is' : 'are'} unread. Listed in Coverage.`;
  copy['90,866'] = null;
  const rowY = [457, 506, 555, 604, 653, 702];
  rowY.forEach((y, index) => {
    const row = rows[index];
    if (!row) {
      for (const x of [100, 397, 578, 688, 792, 899]) copy[`${x},${y}`] = null;
      return;
    }
    const [docId, info] = row;
    copy[`100,${y}`] = docId;
    copy[`397,${y}`] = '—';
    copy[`578,${y}`] = '—';
    copy[`688,${y}`] = '—';
    copy[`792,${y}`] = info.revision;
    copy[`899,${y}`] = `${info.count} observation${info.count === 1 ? '' : 's'}`;
  });
  const header = d.headers[0];
  copy['924,870'] = header
    ? { text: `"${header.observed_header}" needs a field match.`, width: 480 }
    : 'All column headers are mapped.';
  copy['924,893'] = null;
  return { copy, hotspots: [], overlay: unreadPagesOverlay(unread) };
}
