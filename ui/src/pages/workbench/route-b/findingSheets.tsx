import type { ReactNode } from 'react';
import { EvidenceCrop } from '../../../components/evidence/EvidenceCrop';
import type { Claim } from '../../../api/types';
import {
  attributeLabel,
  basisLabel,
  documentName,
  entityLabel,
  operandLabel,
  readableText,
} from '../../../api/labels';
import { isCalculation } from '../FindingCalculation';
import { VERDICT_LABEL } from '../../../design/tokens';
import type { FindingScreenData } from '../findingData';
import type { CopyMap, CutRect, Hotspot, HotspotAction } from './TemplateSheet';
import { PILL_ROW_CUT } from './registerCopy';
import {
  anchorText,
  findingChainage,
  findingPlace,
  formatChainage,
  NOT_REPORTED,
  reviewLabel,
  revisionLabel,
  anchorDocument,
  severityLabel,
  shortId,
  valueText,
} from './format';

export interface FindingSheetResult {
  copy: CopyMap;
  hotspots: Hotspot[];
  overlay?: ReactNode;
  cuts?: CutRect[];
}

interface Context {
  exportHref: string;
  reasonLabel: string | null;
}

const ACTION_BUTTONS: { action: HotspotAction; label: string; x: number; w: number }[] = [
  { action: 'confirm', label: 'Confirm finding', x: 340, w: 130 },
  { action: 'followUp', label: 'Follow-up', x: 490, w: 130 },
  { action: 'notUseful', label: 'Not useful', x: 630, w: 140 },
  { action: 'resolved', label: 'Resolved', x: 778, w: 130 },
];

const HISTORY_TITLE: Record<number, string> = {
  24: 'Follow-up recorded',
  25: 'Recorded as not useful',
  26: 'Observation resolved',
};

function claimText(
  claim: Claim | undefined,
  label: string,
  literal: string | undefined,
  unit: string | null | undefined,
) {
  return claim ? `${label}   ${valueText(literal ?? claim.literal, unit ?? claim.unit)}` : NOT_REPORTED;
}

function commonParts(d: FindingScreenData) {
  const finding = d.finding;
  return {
    finding,
    base: `/findings/${encodeURIComponent(finding.id)}`,
    sid: shortId(finding.id),
    ch: findingChainage(finding, d.claimsById),
    place: findingPlace(finding, d.claimsById),
    claimA: d.claimsById.get(finding.values[0]?.claim_id ?? ''),
    claimB: d.claimsById.get(finding.values[1]?.claim_id ?? ''),
    a0: finding.evidence_pair[0],
    a1: finding.evidence_pair[1],
    verdict: VERDICT_LABEL[finding.verdict] ?? finding.verdict,
    rev: finding.evidence_pair[0]?.revision ?? NOT_REPORTED,
    names: d.docNames,
    text: readableText(finding.observation_text, d.docNames),
  };
}

export function reviewSpanSheet(sheet: 11 | 12, d: FindingScreenData, ctx: Context): FindingSheetResult {
  const p = commonParts(d);
  const f = p.finding;
  const copy: CopyMap = {};
  const hotspots: Hotspot[] = [];

  copy['64,156'] = `${p.sid}   /   ${f.rule_id}   /   ${p.place.label} ${p.place.value}`;
  copy['62,181'] = { text: p.text, width: 1150 };
  copy['65,257'] = { text: `Family ${f.family}   ·   confidence ${f.confidence_level} (categorical level, not a probability)`, width: 1150 };
  copy['81,444'] = p.sid;
  copy['81,472'] = { text: f.rule_id, width: 230, family: 'IBM Plex Mono', weight: 500 };
  copy['97,522.5'] = sheet === 12 ? reviewLabel(d.status) : severityLabel(f.severity);

  // A calculation names each operand by its role (amount, quantity, rate); a comparison names the claim's field.
  const calculation = isCalculation(f);
  const fieldA = calculation ? operandLabel(p.claimA, 0) : attributeLabel(p.claimA?.attribute);
  const fieldB = calculation ? operandLabel(p.claimB, 1) : attributeLabel(p.claimB?.attribute);
  copy['350,364'] = { text: documentName(p.a0?.doc_id, p.names), width: 314 };
  copy['350,406'] = p.a0 ? anchorText(p.a0) : NOT_REPORTED;
  copy['351,452'] = { text: `Asset       ${entityLabel(p.claimA?.entity_key, p.names)}`, width: 314 };
  copy['351,481'] = { text: claimText(p.claimA, fieldA, f.values[0]?.literal, f.values[0]?.unit), width: 314 };
  for (const x of [383, 450, 517]) copy[`${x},521`] = null;

  copy['724,364'] = { text: documentName(p.a1?.doc_id, p.names), width: 314 };
  copy['724,406'] = p.a1 ? anchorText(p.a1) : NOT_REPORTED;
  copy['725,452'] = { text: `Asset       ${entityLabel(p.claimB?.entity_key, p.names)}`, width: 314 };
  copy['725,481'] = { text: claimText(p.claimB, fieldB, f.values[1]?.literal, f.values[1]?.unit), width: 314 };
  for (const x of [757, 824, 891, 958]) copy[`${x},521`] = null;

  copy['1101,433'] = { text: `Governing source   ${f.governing_source ?? 'not determined'}`, width: 250 };
  copy['1101,456'] = { text: `Provision   ${f.provision_ref ?? NOT_REPORTED}`, width: 250 };
  copy['1101,479'] = null;
  copy['1101,502'] = null;
  if (sheet === 12) {
    copy['1101,661'] = `Review state   ${reviewLabel(d.status)}`;
  } else {
    copy['1101,661'] = `Compared at revision ${p.rev}.`;
  }
  copy['1101,683'] = null;
  copy['1101,705'] = null;

  const queueSlots: [string, string, number][] = [
    ['81,602', '81,630', 1],
    ['81,767', '81,795', 2],
  ];
  for (const [idKey, labelKey, index] of queueSlots) {
    const item = d.queue[index];
    if (!item) {
      copy[idKey] = null;
      copy[labelKey] = null;
      continue;
    }
    copy[idKey] = shortId(item.id);
    copy[labelKey] = { text: item.rule_id, family: 'IBM Plex Mono', weight: 500 };
  }
  d.queue.slice(1, 3).forEach((item, index) => {
    const top = index === 0 ? 672 : 837;
    hotspots.push({
      key: `queue-${index}`,
      x: 90,
      y: top,
      w: 180,
      h: 40,
      label: `Open case ${shortId(item.id)}`,
      to: `/findings/${encodeURIComponent(item.id)}`,
    });
  });
  if (!d.queue[1]) {
    copy['97,681.5'] = null;
  }
  if (!d.queue[2]) {
    copy['97,843.5'] = null;
  }

  copy['365,643'] = valueText(f.values[0]?.literal, f.values[0]?.unit);
  copy['739,643'] = valueText(f.values[1]?.literal, f.values[1]?.unit);
  copy['352,756'] = `${p.verdict}   /   ${f.refutations.length} CHECKS COMPLETED`;
  copy['352,798'] = { text: f.suggested_action, width: 690 };
  copy['352,846'] = {
    text: sentence(`Extracted values: ${valueText(f.values[0]?.literal, f.values[0]?.unit)} and ${valueText(f.values[1]?.literal, f.values[1]?.unit)}`),
    width: 690,
  };
  copy['352,869'] = {
    text: `Model stamp: rule ${f.model_stamp.rule_version}, engine ${f.model_stamp.engine_version}.`,
    width: 690,
  };
  copy['1117,798.5'] = reviewLabel(d.status);
  copy['1118,869.5'] = 'Open evidence';
  if (sheet === 12) copy['368,970.5'] = 'Confirmed ✓';

  hotspots.push({ key: 'open-evidence', x: 1110, y: 860, w: 120, h: 36, label: 'Open evidence', to: `${p.base}?view=evidence` });
  for (const button of ACTION_BUTTONS) {
    hotspots.push({
      key: `action-${button.action}`,
      x: button.x,
      y: 950,
      w: button.w,
      h: 42,
      label: button.label,
      action: button.action,
    });
  }

  hotspots.push({ key: 'full-register', x: 90, y: 884, w: 160, h: 40, label: 'Full register', to: '/workbench' });
  hotspots.push({ key: 'back', x: 75, y: 1078, w: 160, h: 40, label: 'Back to register', to: '/workbench' });
  hotspots.push({ key: 'source', x: 276, y: 1078, w: 220, h: 40, label: 'View full source page', to: `${p.base}?view=evidence` });
  hotspots.push({ key: 'letter', x: 526, y: 1078, w: 220, h: 40, label: 'Preview draft letter', href: ctx.exportHref });
  hotspots.push({ key: 'checks', x: 770, y: 1078, w: 200, h: 40, label: 'View seven checks', to: `${p.base}?view=refutation` });
  copy['1017,1089.5'] = null;
  const unbackedControlCover = (
    <div aria-hidden="true" style={{ position: 'absolute', left: 997, top: 1076, width: 163, height: 48, background: '#faf8f3' }} />
  );
  const excerpts = [
    { left: 351, value: f.values[0], anchor: p.a0 },
    { left: 725, value: f.values[1], anchor: p.a1 },
  ];
  const excerptCards = (
    <>
      {excerpts.map((item) => (
        <div key={item.left} className="rb-excerpt" style={{ left: item.left }}>
          {item.value ? (
            <EvidenceCrop claimId={item.value.claim_id} label={item.value.literal} anchor={item.anchor} />
          ) : (
            <p className="rb-evidence__note">No value was cited for this source.</p>
          )}
        </div>
      ))}
    </>
  );
  return { copy, hotspots, overlay: (<>{unbackedControlCover}{excerptCards}</>) };
}

export function differenceSheet(d: FindingScreenData): FindingSheetResult {
  const p = commonParts(d);
  const f = p.finding;
  const copy: CopyMap = {
    '64,156': `${p.sid}   /   BASIS CHECK`,
    '62,181': { text: p.text, width: 1150 },
    '65,257': { text: f.suggested_action, width: 1150 },
    '89,385': { text: documentName(p.a0?.doc_id, p.names), width: 560 },
    '88,452': { text: `${formatChainage(p.claimA?.chainage_m)} m    /    basis ${basisLabel(p.claimA?.basis)}`, width: 560 },
    '89,508': { text: p.a0 ? `${documentName(p.a0.doc_id, p.names)}   ·   ${anchorText(p.a0)}` : NOT_REPORTED, width: 560 },
    '757,385': { text: documentName(p.a1?.doc_id, p.names), width: 560 },
    '756,452': { text: `${formatChainage(p.claimB?.chainage_m)} m    /    basis ${basisLabel(p.claimB?.basis)}`, width: 560 },
    '757,508': { text: p.a1 ? `${documentName(p.a1.doc_id, p.names)}   ·   ${anchorText(p.a1)}` : NOT_REPORTED, width: 560 },
    '89,644': null,
    '89,691': { text: `Verdict ${p.verdict}. Both values stay on the record with their basis.`, width: 1150 },
    '89,717': null,
  };
  return {
    copy,
    hotspots: [
      { key: 'compare', x: 75, y: 826, w: 250, h: 40, label: 'Compare chainage lanes', to: `${p.base}?view=evidence` },
      { key: 'observations', x: 380, y: 826, w: 240, h: 40, label: 'Return to observations', to: '/workbench' },
    ],
  };
}

export function authoritySheet(d: FindingScreenData): FindingSheetResult {
  const p = commonParts(d);
  const f = p.finding;
  const copy: CopyMap = {
    '64,156': `${p.sid}   /   APPLICABILITY REVIEW`,
    '62,181': 'Two authorities disagree',
    '65,257': { text: p.text, width: 1150 },
    '89,385': { text: p.a0 ? anchorDocument(p.a0, p.names) : NOT_REPORTED, width: 560 },
    '88,452': { text: p.a0 ? anchorText(p.a0) : NOT_REPORTED, width: 560 },
    '89,508': { text: f.provision_ref ?? NOT_REPORTED, width: 560 },
    '757,385': { text: p.a1 ? anchorDocument(p.a1, p.names) : NOT_REPORTED, width: 560 },
    '756,452': { text: p.a1 ? anchorText(p.a1) : NOT_REPORTED, width: 560 },
    '757,508': { text: p.a1 ? anchorText(p.a1) : NOT_REPORTED, width: 560 },
    '89,644': null,
    '89,691': { text: f.suggested_action, width: 1150 },
    '89,717': null,
  };
  return {
    copy,
    hotspots: [
      { key: 'timeline', x: 75, y: 826, w: 280, h: 40, label: 'Inspect rule timeline', to: `${p.base}?view=refutation` },
      { key: 'observations', x: 380, y: 826, w: 240, h: 40, label: 'Return to observations', to: '/workbench' },
    ],
  };
}

export function reviewHistorySheet(sheet: 24 | 25 | 26, d: FindingScreenData, ctx: Context): FindingSheetResult {
  const p = commonParts(d);
  const f = p.finding;
  const copy: CopyMap = {
    '64,156': `${p.sid}   /   REVIEW HISTORY`,
    '62,181': HISTORY_TITLE[sheet],
    '65,257': {
      text: `${p.claimA ? entityLabel(p.claimA.entity_key, p.names) : f.rule_id}   ·   ${p.place.label} ${p.place.value}   ·   Revision ${p.rev}`,
      width: 1150,
    },
    '925,474': documentName(p.a0?.doc_id, p.names),
    '925,539': documentName(p.a1?.doc_id, p.names),
    '1125,474': p.a0 ? anchorText(p.a0) : NOT_REPORTED,
    '1125,539': p.a1 ? anchorText(p.a1) : NOT_REPORTED,
    '90,396': reviewLabel(d.status),
    '90,462': sheet === 25 ? `Selected reason: ${ctx.reasonLabel ?? NOT_REPORTED}.` : null,
    '90,491': null,
    '90,634': NOT_REPORTED,
  };
  return {
    copy,
    hotspots: [
      { key: 'inspect', x: 920, y: 630, w: 210, h: 40, label: 'Inspect comparison', to: p.base },
      { key: 'register', x: 75, y: 768, w: 230, h: 40, label: 'Return to register', to: '/workbench' },
    ],
  };
}

export function evidenceSheet(d: FindingScreenData): FindingSheetResult {
  const p = commonParts(d);
  const f = p.finding;
  const hidden = [
    '108,512', '268,512', '108,553', '268,553', '108,599', '268,599', '108,645', '268,645',
    '129,706', '196,706', '263,706', '473,512', '613,512', '473,553', '613,553', '473,599',
    '613,599', '473,645', '613,645', '458,708', '459,755', '96,459', '96,834',
  ];
  const cropId = f.values[0]?.claim_id;
  const cropAnchor = (cropId ? d.claimsById.get(cropId)?.anchor : undefined) ?? p.a0;
  const kicker = cropAnchor === undefined
    ? 'SOURCE EXCERPT'
    : 'page' in cropAnchor.location
      ? 'SOURCE EXCERPT   /   PAGE CROP FROM THE PIPELINE'
      : 'SOURCE EXCERPT   /   WORKBOOK CELL';
  const copy: CopyMap = {
    '64,156': `EVIDENCE   /   ${p.sid}   /   CLAIM A`,
    '62,181': { text: `${documentName(p.a0?.doc_id, p.names)}   ·   ${p.a0 ? anchorText(p.a0) : NOT_REPORTED}`, width: 1150 },
    '65,257': {
      text: `The highlighted region is the source of the value ${valueText(f.values[0]?.literal, f.values[0]?.unit)}.`,
      width: 1150,
    },
    '95,346': kicker,
    '95,389': documentName(p.a0?.doc_id, p.names),
    '962,435': valueText(f.values[0]?.literal, f.values[0]?.unit),
    '1113,564': { text: documentName(p.a0?.doc_id, p.names), width: 230 },
    '1113,610': p.a0 ? revisionLabel(p.a0.revision) : NOT_REPORTED,
    '1113,656': p.a0 ? anchorText(p.a0) : NOT_REPORTED,
    '1113,702': { text: entityLabel(p.claimA?.entity_key, p.names), width: 230 },
    '1113,748': basisLabel(p.claimA?.basis),
  };
  for (const key of hidden) copy[key] = null;
  const overlay = (
    <>
      <div aria-hidden="true" style={{ position: 'absolute', left: 97, top: 696, width: 315, height: 110, background: '#ffffff' }} />
      {cropId ? (
        <div style={{ position: 'absolute', left: 96, top: 380, width: 540, height: 430 }}>
          <EvidenceCrop claimId={cropId} label={f.values[0]?.literal ?? 'the value'} anchor={cropAnchor} />
        </div>
      ) : null}
    </>
  );
  return {
    copy,
    overlay,
    hotspots: [{ key: 'return', x: 972, y: 820, w: 230, h: 40, label: 'Return to comparison', to: p.base }],
  };
}

const REFUTATION_ROWS: { y: number; test: string }[] = [
  { y: 401, test: 'READ' },
  { y: 457, test: 'BASIS' },
  { y: 513, test: 'REVISION' },
  { y: 569, test: 'DEFINITION' },
  { y: 625, test: 'PROVISION' },
  { y: 681, test: 'SUBTOTAL' },
  { y: 737, test: 'ROUNDING' },
];

export function refutationSheet(d: FindingScreenData): FindingSheetResult {
  const p = commonParts(d);
  const f = p.finding;
  const copy: CopyMap = {
    '64,156': `${p.sid}   /   WHY IT WAS RAISED`,
    '62,181': `${f.refutations.length} checks behind the observation`,
    '65,257': { text: `Checks applied by rule ${f.rule_id} before the observation was raised.`, width: 1150 },
    '314,355': null,
  };
  for (const row of REFUTATION_ROWS) {
    const refutation = f.refutations.find((item) => item.test === row.test);
    copy[`314,${row.y}`] = null;
    copy[`859,${row.y}`] = refutation
      ? { text: `${refutation.outcome.replace('_', ' ')}   ·   ${refutation.note}`, width: 720 }
      : NOT_REPORTED;
  }
  return {
    copy,
    hotspots: [{ key: 'back', x: 75, y: 858, w: 240, h: 40, label: 'Back to comparison', to: p.base }],
  };
}

/** A sentence that ends in one full stop, even when its last value already carries one. */
function sentence(text: string): string {
  return text.endsWith('.') ? text : `${text}.`;
}

/** Template sizes that read too large once real text is set in them (template size to size used), by span position. */
const SMALLER_TEXT: Record<string, number> = {
  '62,181': 40,
  '350,364': 20,
  '724,364': 20,
  '1101,379': 21,
  '365,643': 20,
  '739,643': 20,
  '352,798': 19,
  '95,389': 30,
  '962,435': 32,
  '89,385': 20,
  '757,385': 20,
  '88,452': 22,
  '756,452': 22,
};

/** The template's decorative pill row is removed from every finding sheet (as on the register sheets). */
export function findingSheetFor(sheet: number, d: FindingScreenData, ctx: Context): FindingSheetResult {
  const result = buildFindingSheet(sheet, d, ctx);
  const copy: CopyMap = { ...result.copy };
  for (const [key, size] of Object.entries(SMALLER_TEXT)) {
    const value = copy[key];
    if (value === undefined || value === null) continue;
    copy[key] = typeof value === 'string' ? { text: value, size } : { ...value, size };
  }
  return { ...result, copy, cuts: [PILL_ROW_CUT, ...(result.cuts ?? [])] };
}

function buildFindingSheet(sheet: number, d: FindingScreenData, ctx: Context): FindingSheetResult {
  switch (sheet) {
    case 11:
    case 12:
      return reviewSpanSheet(sheet, d, ctx);
    case 13:
      return evidenceSheet(d);
    case 14:
      return differenceSheet(d);
    case 15:
      return authoritySheet(d);
    case 24:
    case 25:
    case 26:
      return reviewHistorySheet(sheet, d, ctx);
    case 30:
      return refutationSheet(d);
    default:
      throw new Error(`Unknown finding sheet ${sheet}`);
  }
}
