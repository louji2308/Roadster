// Link findings to their evidence cells and order the source documents from the server's overview.

import { getOverview, getStructureMatrix, isRouteUnavailable, listFindings } from '../../api/client';
import type {
  Finding,
  OverviewDocument,
  RunOverviewResponse,
  Severity,
  StructureMatrixResponse,
  Verdict,
} from '../../api/types';
import type { MatrixRow } from './structureMatrix';

export interface MatrixData {
  matrix: StructureMatrixResponse;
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

export type RowFilter = 'all' | 'finding' | 'not-reported';

/** Loads the three sources for one workspace. Each comes from the server; nothing is derived here. */
export async function loadMatrixData(projectId: string): Promise<MatrixData> {
  try {
    const [matrix, findings, overview] = await Promise.all([
      getStructureMatrix(projectId),
      listFindings(projectId),
      getOverview(projectId),
    ]);
    return { matrix, findings: findings.items, overview };
  } catch (error) {
    if (isRouteUnavailable(error)) {
      throw new Error('The structure comparison requires the updated local API.');
    }
    throw error;
  }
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

/** Only findings cited by the cells on this exact matched or single-source row qualify. */
export function findingsByRow(rows: MatrixRow[], byClaim: Map<string, FindingRef[]>): Map<string, FindingRef[]> {
  return new Map(rows.map((row) => [
    row.key,
    findingsForClaims(Object.values(row.cells).flatMap((cell) => cell?.claimIds ?? []), byClaim),
  ]));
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
