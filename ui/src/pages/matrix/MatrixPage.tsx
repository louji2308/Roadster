import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, SeverityBadge, StampBand, StatePanel } from '../../components/kit';
import { docTypeLabel } from '../../api/labels';
import { shortId } from '../workbench/route-b/format';
import { MACHINE_GENERATED_COPY } from '../coverage/TemplateCanvas';
import { useProjectResource } from '../coverage/useProjectResource';
import { buildStructureMatrix, NOT_REPORTED } from './structureMatrix';
import type { MatrixRow } from './structureMatrix';
import {
  filterCounts,
  findingsByClaim,
  findingsByRow,
  findingsForClaims,
  loadMatrixData,
  orderColumns,
  rowMatchesFilter,
} from './matrixFindings';
import type { ColumnHeader, FindingRef, MatrixData, RowFilter } from './matrixFindings';
import './matrix.css';

const FILTERS: { value: RowFilter; label: string }[] = [
  { value: 'all', label: 'All rows' },
  { value: 'finding', label: 'Rows with a finding' },
  { value: 'not-reported', label: 'Rows with a not-reported cell' },
];

const MATCH_LABEL: Record<MatrixRow['status'], string> = {
  LINKED: 'Matched',
  REVISION: 'Revision match',
  SINGLE_SOURCE: 'Single source',
  UNRESOLVED: 'Match unresolved',
};

export function MatrixPage() {
  const [resource, retry] = useProjectResource(loadMatrixData);
  return (
    <div className="coverage-page matrix-page">
      <StampBand text={MACHINE_GENERATED_COPY} />
      <span className="coverage-eyebrow">MATRIX   /   STRUCTURES BY DOCUMENT</span>
      <h1 className="coverage-title">Structure comparison</h1>
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading structures" text="Reading the structure claims and findings from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Structures could not load" text={resource.message} actionLabel="Retry" onAction={retry} />
      )}
      {resource.state === 'not-run' && (
        <StatePanel kind="empty" title="No run yet for this workspace" text="Run the package to produce structure claims." />
      )}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No structures yet" text="Import a package to see its structures." />
      )}
      {resource.state === 'ready' && <MatrixView data={resource.data} />}
    </div>
  );
}

function MatrixView({ data }: { data: MatrixData }) {
  const [filter, setFilter] = useState<RowFilter>('all');

  const derived = useMemo(() => {
    const matrix = buildStructureMatrix(data.matrix);
    const columns = orderColumns(matrix.documents, data.overview.documents);
    const docIds = columns.map((column) => column.docId);
    const byClaim = findingsByClaim(data.findings);
    const rowFindingMap = findingsByRow(matrix.rows, byClaim);
    return {
      matrix,
      columns,
      docIds,
      byClaim,
      rowFindingMap,
      counts: filterCounts(matrix.rows, docIds, rowFindingMap),
    };
  }, [data]);

  if (derived.matrix.rows.length === 0) {
    return (
      <>
        <StatePanel kind="empty" title="No identified structures" text="This run has no usable structure identities for the matrix." />
        <Link to="/coverage">Review extraction coverage</Link>
      </>
    );
  }

  const rows = derived.matrix.rows.filter((row) =>
    rowMatchesFilter(row, filter, derived.docIds, derived.rowFindingMap),
  );

  return (
    <>
      <p className="matrix-note-line">
        Matched structures share a row. Single-source and unresolved entries have their own rows.
        {' '}<Link to="/coverage">Review extraction coverage</Link>
      </p>
      {data.findings.length === 0 && (
        <p className="matrix-note-line" data-testid="matrix-no-findings">
          This run recorded no findings, so no cell is marked. Rules checked: {data.overview.coverage.checked} of{' '}
          {data.overview.coverage.eligible} eligible.
        </p>
      )}
      <div className="matrix-filters" role="group" aria-label="Filter rows">
        {FILTERS.map((option) => (
          <Button
            key={option.value}
            variant={filter === option.value ? 'filled' : 'ghost'}
            size="sm"
            aria-pressed={filter === option.value}
            onClick={() => setFilter(option.value)}
          >
            {option.label} ({derived.counts[option.value]})
          </Button>
        ))}
      </div>
      {rows.length === 0 ? (
        <StatePanel kind="empty" title="No rows match this filter" text="Choose another filter to see the other rows." />
      ) : (
        <MatrixTable rows={rows} derived={derived} />
      )}
    </>
  );
}

interface DerivedMatrix {
  columns: ColumnHeader[];
  byClaim: Map<string, FindingRef[]>;
}

function MatrixTable({ rows, derived }: { rows: MatrixRow[]; derived: DerivedMatrix }) {
  return (
    <div className="matrix-wrap">
      <table className="matrix-table">
        <thead>
          <tr>
            <th scope="col">Structure</th>
            <th scope="col">Chainage</th>
            {derived.columns.map((column, columnIndex) => (
              <th scope="col" key={`${columnIndex}:${column.docId}`} className="matrix-col">
                <span className="matrix-col__label">{column.label ?? NOT_REPORTED}</span>
                <span className="matrix-col__meta">Type: {docTypeLabel(column.documentType)}</span>
                <span className="matrix-col__meta">Revision: {column.revision ?? NOT_REPORTED}</span>
                {column.revisionSeries && <span className="matrix-chip">revision series</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">
                <span className="matrix-col__label">{row.label}</span>
                <span className="matrix-col__meta">{MATCH_LABEL[row.status]}</span>
                {row.reason && <span className="matrix-col__meta">{row.reason}</span>}
              </th>
              <td>{row.chainage ?? NOT_REPORTED}</td>
              {derived.columns.map((column, columnIndex) => {
                const cell = row.cells[column.docId];
                if (!cell) {
                  return (
                    <td key={`${columnIndex}:${column.docId}`} className="matrix-cell matrix-cell--empty">
                      <span className="matrix-empty">{NOT_REPORTED}</span>
                    </td>
                  );
                }
                const refs = findingsForClaims(cell.claimIds, derived.byClaim);
                return (
                  <td key={`${columnIndex}:${column.docId}`} className={refs.length > 0 ? 'matrix-cell matrix-cell--flagged' : 'matrix-cell'}>
                    {cell.lines.map((line, lineIndex) => (
                      <div key={`${lineIndex}:${line}`}>{line}</div>
                    ))}
                    {refs.map((ref, refIndex) => (
                      <span className="matrix-flag" key={`${refIndex}:${ref.id}`}>
                        <SeverityBadge severity={ref.severity} />
                        <span className="matrix-flag__rule">{ref.ruleId}</span>
                        <Link className="matrix-link" to={`/findings/${encodeURIComponent(ref.id)}`}>
                          {shortId(ref.id)}
                        </Link>
                      </span>
                    ))}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
