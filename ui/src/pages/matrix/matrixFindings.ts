// Finding data around the structure matrix (W4). Everything here groups, orders or links what the
// server returned: no severity, verdict or count is computed or invented. The UI never states that a
// structure is missing from a document on its own; only a STRUCT-MISSING finding adds that note.

import { getChainageSpine, getOverview, listFindings } from '../../api/client';
import type {
  Claim,
  Finding,
  OverviewDocument,
  RunOverviewResponse,
  Severity,
  Verdict,
} from '../../api/types';
import type { MatrixRow } from './structureMatrix';

export const STRUCT_MISSING_RULE = 'STRUCT-MISSING';

export interface MatrixData {
  claims: Claim[];
  findings: Finding[];
  overview: RunOverviewResponse;
}

/** One matrix column. Fields the overview does not give are null (shown as "not reported"). */
export interface ColumnHeader {
  docId: string;
  label: string | null;
  documentType: string | null;
  revision: string | null;
  lineageId: string | null;
  /** True when another document in the run shares this document's lineage_id. */
  revisionSeries: boolean;
}

export interface FindingRef {
  id: string;
  ruleId: string;
  severity: Severity;
  verdict: Verdict;
}

export interface StructMissingNote {
  findingId: string;
  /** File name of the document that lists the structure (from the overview label). */
  listedIn: string;
}

export type RowFilter = 'all' | 'finding' | 'not-reported';

/** Loads the three sources for one workspace. Each comes from the server; nothing is derived here. */
export async function loadMatrixData(projectId: string): Promise<MatrixData> {
  const [spine, findings, overview] = await Promise.all([
    getChainageSpine(projectId),
    listFindings(projectId),
    getOverview(projectId),
  ]);
  return { claims: spine.claims, findings: findings.items, overview };
}

export function findingRef(finding: Finding): FindingRef {
  return { id: finding.id, ruleId: finding.rule_id, severity: finding.severity, verdict: finding.verdict };
}

/** Maps each claim id to the findings whose values cite it, in the order the server listed them. */
export function findingsByClaim(findings: Finding[]): Map<string, FindingRef[]> {
  const map = new Map<string, FindingRef[]>();
  for (const finding of findings) {
    const seen = new Set<string>();
    for (const value of finding.values) {
      if (seen.has(value.claim_id)) continue;
      seen.add(value.claim_id);
      const list = map.get(value.claim_id) ?? [];
      list.push(findingRef(finding));
      map.set(value.claim_id, list);
    }
  }
  return map;
}

/** Findings cited by any claim in a matrix cell, de-duplicated and in first-seen order. */
export function findingsForClaims(claimIds: string[], byClaim: Map<string, FindingRef[]>): FindingRef[] {
  const seen = new Set<string>();
  const out: FindingRef[] = [];
  for (const claimId of claimIds) {
    for (const ref of byClaim.get(claimId) ?? []) {
      if (seen.has(ref.id)) continue;
      seen.add(ref.id);
      out.push(ref);
    }
  }
  return out;
}

/** Maps each matrix row key (structure entity key) to the findings that cite a claim of that row. */
export function findingsByRow(
  findings: Finding[],
  claimsById: Map<string, Claim>,
): Map<string, FindingRef[]> {
  const map = new Map<string, FindingRef[]>();
  for (const finding of findings) {
    const keys = new Set<string>();
    for (const value of finding.values) {
      const claim = claimsById.get(value.claim_id);
      if (claim) keys.add(claim.entity_key);
    }
    for (const key of keys) {
      const list = map.get(key) ?? [];
      list.push(findingRef(finding));
      map.set(key, list);
    }
  }
  return map;
}

/**
 * STRUCT-MISSING findings that cite a claim of this row from a document other than the column's.
 * Each note names the document that lists the structure, taken from the overview label.
 */
export function structMissingNotes(
  row: MatrixRow,
  docId: string,
  findings: Finding[],
  claimsById: Map<string, Claim>,
  labelFor: (docId: string) => string | null,
): StructMissingNote[] {
  const notes: StructMissingNote[] = [];
  for (const finding of findings) {
    if (finding.rule_id !== STRUCT_MISSING_RULE) continue;
    const listing = finding.values
      .map((value) => claimsById.get(value.claim_id))
      .find((claim): claim is Claim => claim !== undefined && claim.entity_key === row.key && claim.anchor.doc_id !== docId);
    if (!listing) continue;
    notes.push({
      findingId: finding.id,
      listedIn: labelFor(listing.anchor.doc_id) ?? listing.anchor.doc_id,
    });
  }
  return notes;
}

/**
 * Orders the matrix documents so that revisions of one document sit next to each other, ordered by
 * revision text. A group takes the position of its first member in the incoming order.
 */
export function orderColumns(docIds: string[], overviewDocs: OverviewDocument[]): ColumnHeader[] {
  const byId = new Map(overviewDocs.map((doc) => [doc.doc_id, doc]));
  const lineageCount = new Map<string, number>();
  for (const doc of overviewDocs) {
    if (doc.lineage_id) lineageCount.set(doc.lineage_id, (lineageCount.get(doc.lineage_id) ?? 0) + 1);
  }
  const headerFor = (docId: string): ColumnHeader => {
    const doc = byId.get(docId);
    const lineageId = doc?.lineage_id ?? null;
    return {
      docId,
      label: doc?.label || null,
      documentType: doc?.document_type || null,
      revision: doc?.revision || null,
      lineageId,
      revisionSeries: lineageId !== null && (lineageCount.get(lineageId) ?? 0) > 1,
    };
  };

  const placed = new Set<string>();
  const out: ColumnHeader[] = [];
  for (const docId of docIds) {
    if (placed.has(docId)) continue;
    const lineageId = byId.get(docId)?.lineage_id ?? null;
    const group = lineageId
      ? docIds.filter((other) => byId.get(other)?.lineage_id === lineageId)
      : [docId];
    const ordered = [...group].sort((a, b) =>
      (byId.get(a)?.revision ?? '').localeCompare(byId.get(b)?.revision ?? '', undefined, { numeric: true }),
    );
    for (const member of ordered) {
      if (placed.has(member)) continue;
      placed.add(member);
      out.push(headerFor(member));
    }
  }
  return out;
}

export function rowHasNotReported(row: MatrixRow, docIds: string[]): boolean {
  return docIds.some((docId) => !row.cells[docId]);
}

export function rowMatchesFilter(
  row: MatrixRow,
  filter: RowFilter,
  docIds: string[],
  rowFindingMap: Map<string, FindingRef[]>,
): boolean {
  if (filter === 'all') return true;
  if (filter === 'finding') return (rowFindingMap.get(row.key)?.length ?? 0) > 0;
  return rowHasNotReported(row, docIds);
}

/** Counts for the three filters, computed from the rows themselves. */
export function filterCounts(
  rows: MatrixRow[],
  docIds: string[],
  rowFindingMap: Map<string, FindingRef[]>,
): Record<RowFilter, number> {
  return {
    all: rows.length,
    finding: rows.filter((row) => rowMatchesFilter(row, 'finding', docIds, rowFindingMap)).length,
    'not-reported': rows.filter((row) => rowMatchesFilter(row, 'not-reported', docIds, rowFindingMap)).length,
  };
}
