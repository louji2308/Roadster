import { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { downloadExport, listFindings, type ExportKind } from '../../api/client';
import type { FindingListResponse } from '../../api/types';
import { StampBand, StatePanel } from '../../components/kit';
import { plural, useProjectResource } from '../coverage/useProjectResource';
import { MACHINE_GENERATED_COPY } from '../coverage/TemplateCanvas';
import './exports.css';

interface ExportState {
  projectId: string;
  findings: FindingListResponse;
}

const EXPORTS: ReadonlyArray<{ kind: ExportKind; title: string; text: string; button: string }> = [
  {
    kind: 'dashboard',
    title: 'DPR review dashboard',
    text: 'A one-page PDF with finding breakdowns, review progress, coverage gaps and the first findings to review.',
    button: 'Download dashboard (.pdf)',
  },
  {
    kind: 'letter',
    title: 'Draft review letter',
    text: 'A PDF letter of this run’s observations, marked for officer review.',
    button: 'Download letter (.pdf)',
  },
  {
    kind: 'workbook',
    title: 'Review workbook',
    text: 'An XLSX workbook with the observations, the coverage record and the run record, marked for officer review.',
    button: 'Download workbook (.xlsx)',
  },
];

async function fetchExportState(projectId: string): Promise<ExportState> {
  return { projectId, findings: await listFindings(projectId) };
}

export function ExportsPage() {
  const [resource, retry] = useProjectResource(fetchExportState);
  return (
    <div className="exports-page">
      <StampBand text={MACHINE_GENERATED_COPY} />
      <span className="exports-eyebrow">REPORTS   /   EXPORTS</span>
      <h1 className="exports-title">Reports and exports</h1>

      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading exports" text="Reading the run from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Exports are not ready" text={resource.message} actionLabel="Try again" onAction={retry} />
      )}
      {resource.state === 'not-run' && (
        <StatePanel kind="empty" title="No run yet for this workspace" text="Run the package before exporting its results." />
      )}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No projects available" text="Import a package before preparing exports." />
      )}
      {resource.state === 'ready' && <ExportCards state={resource.data} />}
    </div>
  );
}

function ExportCards({ state }: { state: ExportState }) {
  const [pending, setPending] = useState<ExportKind | null>(null);
  const [error, setError] = useState<string | null>(null);
  const total = state.findings.total;

  async function download(kind: ExportKind) {
    setPending(kind);
    setError(null);
    try {
      await downloadExport(state.projectId, kind);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'the export could not be downloaded');
    } finally {
      setPending(null);
    }
  }

  return (
    <>
      <p className="exports-body">
        {total === 0
          ? 'This run raised no observations.'
          : `${total} ${plural(total, 'observation', 'observations')} in this workspace’s run.`}
      </p>
      {error && (
        <div role="alert" className="exports-alert">
          {`Export not downloaded. ${error}`}
        </div>
      )}
      <div className="exports-grid">
        {EXPORTS.map((item) => (
          <article key={item.kind} className="exports-card">
            <h2 className="exports-section">{item.title}</h2>
            <p className="exports-body">{item.text}</p>
            <button
              type="button"
              className="exports-button"
              disabled={pending !== null}
              onClick={() => void download(item.kind)}
            >
              {pending === item.kind ? 'Preparing…' : item.button}
            </button>
          </article>
        ))}
      </div>
    </>
  );
}

export function DraftLetterPage() {
  return <Navigate to="/exports" replace />;
}

export function WorkbookPreviewPage() {
  return <Navigate to="/exports" replace />;
}
