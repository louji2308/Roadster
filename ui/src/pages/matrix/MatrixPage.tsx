import { getChainageSpine } from '../../api/client';
import { StampBand, StatePanel } from '../../components/kit';
import { MACHINE_GENERATED_COPY } from '../coverage/TemplateCanvas';
import { useProjectResource } from '../coverage/useProjectResource';
import { buildStructureMatrix, NOT_REPORTED } from './structureMatrix';

export function MatrixPage() {
  const [resource, retry] = useProjectResource(getChainageSpine);
  return (
    <div className="coverage-page">
      <StampBand text={MACHINE_GENERATED_COPY} />
      <span className="coverage-eyebrow">MATRIX   /   STRUCTURES BY DOCUMENT</span>
      <h1 className="coverage-title">Structure comparison</h1>
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading structures" text="Reading the structure claims from the server." />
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
      {resource.state === 'ready' && <MatrixTable claims={resource.data.claims} />}
    </div>
  );
}

function MatrixTable({ claims }: { claims: Parameters<typeof buildStructureMatrix>[0] }) {
  const matrix = buildStructureMatrix(claims);
  if (matrix.rows.length === 0) {
    return <StatePanel kind="empty" title="No structure claims" text="The run produced no structure claims to compare." />;
  }
  return (
    <div className="matrix-wrap">
      <table className="matrix-table">
        <thead>
          <tr>
            <th scope="col">Structure</th>
            <th scope="col">Chainage</th>
            {matrix.documents.map((doc) => (
              <th scope="col" key={doc}>{doc}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">{row.key}</th>
              <td>{row.chainage || NOT_REPORTED}</td>
              {matrix.documents.map((doc) => {
                const cell = row.cells[doc];
                return (
                  <td key={doc}>
                    {cell ? cell.lines.map((line) => <div key={line}>{line}</div>) : NOT_REPORTED}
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
