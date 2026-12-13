// Render the rows selected by the backend matcher and preserve each cell's source claims.

import type { Claim, StructureMatrixResponse, StructureMatrixRow } from '../../api/types';

export const NOT_REPORTED = 'not reported';

export interface MatrixCell {
  lines: string[];
  claimIds: string[];
}

export interface MatrixRow {
  key: string;
  label: string;
  chainage: string | null;
  status: StructureMatrixRow['status'];
  reason: string | null;
  cells: Record<string, MatrixCell | undefined>;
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

export function buildStructureMatrix(matrix: StructureMatrixResponse): StructureMatrix {
  const documents = [...new Set(matrix.rows.flatMap((row) => row.cells.map((cell) => cell.doc_id)))].sort();
  // The row's own id plus its position: two rows can share a member set, and a React key must still be unique.
  const rows = matrix.rows.map((row, index): MatrixRow => ({
    key: `${row.id}#${index}`,
    label: row.label,
    chainage: row.chainage ?? null,
    status: row.status,
    reason: row.reason ?? null,
    cells: Object.fromEntries(row.cells.map((cell) => [cell.doc_id, {
      lines: [...new Set(cell.claims.map(lineFor))],
      claimIds: cell.claims.map((claim) => claim.id),
    }])),
  }));
  return { documents, rows };
}
