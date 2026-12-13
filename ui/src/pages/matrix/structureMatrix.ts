// Structure comparison matrix (P10-11). Built only from claims the server serves; no value is
// computed here. Rows are structure keys ordered by their stated chainage text; columns are the
// documents that carried a claim for the structure. A missing cell reads "not reported".

import type { Claim } from '../../api/types';

export const NOT_REPORTED = 'not reported';

export interface MatrixCell {
  lines: string[];
  claimIds: string[];
}

export interface MatrixRow {
  key: string;
  chainage: string;
  cells: Record<string, MatrixCell | null>;
}

export interface StructureMatrix {
  documents: string[];
  rows: MatrixRow[];
}

function lineFor(claim: Claim): string {
  if (claim.empty_state) {
    return `${claim.attribute}: ${claim.empty_state.toLowerCase()}`;
  }
  const unit = claim.unit ? ` ${claim.unit}` : '';
  return `${claim.attribute}: ${claim.literal}${unit}`;
}

function compareChainage(a: string, b: string): number {
  return a.localeCompare(b, undefined, { numeric: true });
}

export function buildStructureMatrix(claims: Claim[]): StructureMatrix {
  // A table row is a structure when it carries a chainage or a structure type (same rule as the server).
  const structureKeys = new Set(
    claims
      .filter((claim) => claim.entity_type === 'table_row' && (claim.attribute === 'chainage' || claim.attribute === 'structure_type'))
      .map((claim) => `${claim.anchor.doc_id}\u0000${claim.entity_key}`),
  );
  const structures = claims.filter(
    (claim) => claim.entity_type === 'table_row' && structureKeys.has(`${claim.anchor.doc_id}\u0000${claim.entity_key}`),
  );
  const documents = Array.from(new Set(structures.map((claim) => claim.anchor.doc_id))).sort();
  const byKey = new Map<string, { chainage: string; cells: Record<string, MatrixCell | null> }>();

  for (const claim of structures) {
    let row = byKey.get(claim.entity_key);
    if (!row) {
      row = { chainage: '', cells: {} };
      for (const doc of documents) row.cells[doc] = null;
      byKey.set(claim.entity_key, row);
    }
    if (claim.attribute === 'chainage' && !row.chainage) {
      row.chainage = claim.literal;
    }
    const doc = claim.anchor.doc_id;
    const cell = row.cells[doc] ?? { lines: [], claimIds: [] };
    cell.lines.push(lineFor(claim));
    cell.claimIds.push(claim.id);
    row.cells[doc] = cell;
  }

  const rows: MatrixRow[] = Array.from(byKey.entries()).map(([key, row]) => ({
    key,
    chainage: row.chainage,
    cells: row.cells,
  }));
  rows.sort((a, b) => compareChainage(a.chainage || a.key, b.chainage || b.key));
  return { documents, rows };
}
