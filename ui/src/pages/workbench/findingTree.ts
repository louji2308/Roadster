import type { Finding } from '../../api/types';
import { SEVERITIES } from '../../design/tokens';
import type { ReviewStatus } from '../../design/tokens';

/**
 * Pure grouping and sorting for the findings tree. No React, no API.
 * Each finding lands in one primary branch, chosen by its canonical family.
 */

export type GroupId = 'documents' | 'chainage' | 'structures' | 'quantities' | 'standards' | 'other';

export interface TreeGroupDef {
  id: Exclude<GroupId, 'other'>;
  label: string;
  families: readonly string[];
}

export const TREE_GROUPS: readonly TreeGroupDef[] = [
  {
    id: 'documents',
    label: 'Document disagreements',
    families: ['ATTR-DRIFT', 'UNIT-MISMATCH', 'IDENTITY', 'PREC-AMBIGUOUS', 'REVISION-CHANGE'],
  },
  {
    id: 'chainage',
    label: 'Chainage, schedules, and alignment',
    families: ['CHAIN-ORDER', 'CHAIN-LIMIT', 'BASIS-MIX', 'INTERVAL-GAP', 'DERIVATION', 'KMZ-SPACING', 'ALIGNMENT-LENGTH'],
  },
  {
    id: 'structures',
    label: 'Structures and counts',
    families: ['COUNT-MISMATCH', 'STRUCT-MISSING', 'SPAN-LIMIT', 'CLEARANCE-LIMIT'],
  },
  {
    id: 'quantities',
    label: 'Quantities, costs, and workbooks',
    families: ['ARITH-TOTAL', 'NUM-WORDS', 'BOQ-DUP', 'BOQ-UNIT', 'BOQ-QTY-LENGTH', 'WORKBOOK-ERROR'],
  },
  {
    id: 'standards',
    label: 'Standards and references',
    families: ['EDITION-CITE', 'CODE-LIMIT', 'XREF-DANGLING'],
  },
];

export const OTHER_GROUP_LABEL = 'Other findings';
export const NO_FAMILY_LABEL = 'No family recorded';

const FAMILY_GROUP = new Map<string, GroupId>(
  TREE_GROUPS.flatMap((group) => group.families.map((family) => [family, group.id] as const)),
);

const GROUP_LABEL = new Map<GroupId, string>([
  ...TREE_GROUPS.map((group) => [group.id, group.label] as const),
  ['other', OTHER_GROUP_LABEL],
]);

const SEVERITY_RANK = new Map<string, number>(SEVERITIES.map((severity, index) => [severity, index]));

/** The canonical family: trimmed and upper-cased, or an empty string when the run records none. */
export function canonicalFamily(finding: Finding): string {
  return (finding.family ?? '').trim().toUpperCase();
}

/** The family key used for the second tree level. Findings without a family share one key. */
export function familyKeyOf(finding: Finding): string {
  return canonicalFamily(finding) || '';
}

export function groupIdOf(finding: Finding): GroupId {
  return FAMILY_GROUP.get(canonicalFamily(finding)) ?? 'other';
}

export function groupLabelOf(id: GroupId): string {
  return GROUP_LABEL.get(id) ?? OTHER_GROUP_LABEL;
}

export function familyLabelOf(key: string): string {
  return key === '' ? NO_FAMILY_LABEL : key;
}

/** A finding is "open" when its status is OPEN; a finding with no recorded status is OPEN too. */
export function statusOf(finding: Finding, statusById: ReadonlyMap<string, ReviewStatus>): ReviewStatus {
  return statusById.get(finding.id) ?? 'OPEN';
}

/** Keeps the first occurrence of each finding.id, so a finding matched by two rule filters counts once. */
export function uniqueFindings(list: readonly Finding[]): Finding[] {
  const seen = new Map<string, Finding>();
  for (const finding of list) {
    if (!seen.has(finding.id)) seen.set(finding.id, finding);
  }
  return [...seen.values()];
}

function attentionRank(status: ReviewStatus): number {
  return status === 'OPEN' || status === 'FOLLOW_UP' ? 0 : 1;
}

/**
 * Within a branch: open and follow-up first, then the SEVERITIES order, then the stable finding ID.
 */
export function compareFindings(
  a: Finding,
  b: Finding,
  statusById: ReadonlyMap<string, ReviewStatus>,
): number {
  const byStatus = attentionRank(statusOf(a, statusById)) - attentionRank(statusOf(b, statusById));
  if (byStatus !== 0) return byStatus;
  const bySeverity = (SEVERITY_RANK.get(a.severity) ?? SEVERITIES.length)
    - (SEVERITY_RANK.get(b.severity) ?? SEVERITIES.length);
  if (bySeverity !== 0) return bySeverity;
  if (a.id === b.id) return 0;
  return a.id < b.id ? -1 : 1;
}

export interface TreeCounts {
  /** Unique findings in the run (full totals). */
  total: number;
  /** Findings with status OPEN in the run. */
  open: number;
  /** Findings with status FOLLOW_UP in the run, counted separately from open. */
  followUp: number;
  /** Findings that match the current filters and are shown in the tree. */
  shown: number;
}

export interface TreeFamily extends TreeCounts {
  /** Canonical family key; empty when the run records no family. */
  key: string;
  label: string;
  /** Visible findings in this family, in display order. */
  findings: Finding[];
}

export interface TreeBranch extends TreeCounts {
  id: GroupId;
  label: string;
  families: TreeFamily[];
}

export interface FindingTree extends TreeCounts {
  branches: TreeBranch[];
}

function countsOf(findings: readonly Finding[], shownIds: ReadonlySet<string>, statusById: ReadonlyMap<string, ReviewStatus>): TreeCounts {
  let open = 0;
  let followUp = 0;
  let shown = 0;
  for (const finding of findings) {
    const status = statusOf(finding, statusById);
    if (status === 'OPEN') open += 1;
    if (status === 'FOLLOW_UP') followUp += 1;
    if (shownIds.has(finding.id)) shown += 1;
  }
  return { total: findings.length, open, followUp, shown };
}

function familyOrder(groupId: GroupId, keys: string[]): string[] {
  const declared = TREE_GROUPS.find((group) => group.id === groupId)?.families ?? [];
  const rank = (key: string) => {
    const index = declared.indexOf(key);
    return index === -1 ? declared.length : index;
  };
  return [...keys].sort((a, b) => (rank(a) - rank(b)) || (a < b ? -1 : a > b ? 1 : 0));
}

/**
 * Builds the tree. Counts come from `all` (the unfiltered run). Leaves come from `visible`
 * (the findings matching the current filters). A finding in both sets is counted once.
 */
export function buildFindingTree(
  all: readonly Finding[],
  visible: readonly Finding[],
  statusById: ReadonlyMap<string, ReviewStatus>,
): FindingTree {
  const pool = uniqueFindings([...all, ...visible]);
  const shownIds = new Set(uniqueFindings(visible).map((finding) => finding.id));
  const visibleUnique = pool.filter((finding) => shownIds.has(finding.id));

  const groupOrder: GroupId[] = [...TREE_GROUPS.map((group) => group.id), 'other'];
  const branches: TreeBranch[] = [];

  for (const groupId of groupOrder) {
    const inGroup = pool.filter((finding) => groupIdOf(finding) === groupId);
    if (inGroup.length === 0) continue;

    const keys = familyOrder(groupId, [...new Set(inGroup.map(familyKeyOf))]);
    const families: TreeFamily[] = keys.map((key) => {
      const members = inGroup.filter((finding) => familyKeyOf(finding) === key);
      const shownHere = visibleUnique
        .filter((finding) => familyKeyOf(finding) === key && groupIdOf(finding) === groupId)
        .sort((a, b) => compareFindings(a, b, statusById));
      return {
        key,
        label: familyLabelOf(key),
        findings: shownHere,
        ...countsOf(members, shownIds, statusById),
      };
    });

    branches.push({
      id: groupId,
      label: groupLabelOf(groupId),
      families,
      ...countsOf(inGroup, shownIds, statusById),
    });
  }

  return { branches, ...countsOf(pool, shownIds, statusById) };
}
