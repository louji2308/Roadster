import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fetchExport, listFindings, saveExport, type ExportKind } from '../../api/client';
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
      const { blob, filename } = await fetchExport(state.projectId, kind);
      saveExport(blob, filename);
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

/**
 * One export on its own page: the letter is previewed in the page from the real file, and the workbook
 * (which a browser cannot show) is described with a clear download. Both come from the same export the cards download.
 */
function ExportPage({ kind }: { kind: 'letter' | 'workbook' }) {
  const [resource, retry] = useProjectResource(fetchExportState);
  const item = EXPORTS.find((entry) => entry.kind === kind);
  return (
    <div className="exports-page">
      <StampBand text={MACHINE_GENERATED_COPY} />
      <span className="exports-eyebrow">REPORTS   /   EXPORTS</span>
      <h1 className="exports-title">{item?.title}</h1>
      <p className="exports-body">{item?.text}</p>
      <p className="exports-body">
        <Link to="/exports">All exports</Link>
      </p>
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading export" text="Reading the run from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Export is not ready" text={resource.message} actionLabel="Try again" onAction={retry} />
      )}
      {resource.state === 'not-run' && (
        <StatePanel kind="empty" title="No run yet for this workspace" text="Run the package before exporting its results." />
      )}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No projects available" text="Import a package before preparing exports." />
      )}
      {resource.state === 'ready' && <ExportBody kind={kind} state={resource.data} />}
    </div>
  );
}

function ExportBody({ kind, state }: { kind: 'letter' | 'workbook'; state: ExportState }) {
  const [file, setFile] = useState<{ blob: Blob; filename: string } | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const total = state.findings.total;
  const item = EXPORTS.find((entry) => entry.kind === kind);

  // The letter is fetched once for the preview; the workbook is fetched only when downloaded.
  useEffect(() => {
    if (kind !== 'letter') return;
    let active = true;
    let url: string | null = null;
    fetchExport(state.projectId, kind)
      .then((fetched) => {
        if (!active) return;
        url = URL.createObjectURL(fetched.blob);
        setFile(fetched);
        setPreviewUrl(url);
      })
      .catch((caught: unknown) => {
        if (active) setError(caught instanceof Error ? caught.message : 'the letter could not be read');
      });
    return () => {
      active = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [kind, state.projectId]);

  async function download() {
    setPending(true);
    setError(null);
    try {
      const fetched = file ?? (await fetchExport(state.projectId, kind));
      saveExport(fetched.blob, fetched.filename);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'the export could not be downloaded');
    } finally {
      setPending(false);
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
          {`Export not available. ${error}`}
        </div>
      )}
      <button type="button" className="exports-button" disabled={pending} onClick={() => void download()}>
        {pending ? 'Preparing…' : item?.button}
      </button>
      {kind === 'letter' ? (
        previewUrl ? (
          <iframe className="exports-preview" title="Draft review letter preview" src={previewUrl} />
        ) : error ? null : (
          <p className="exports-body">Preparing the letter preview…</p>
        )
      ) : (
        <p className="exports-body">
          A workbook cannot be previewed in the browser. The file has three sheets: Findings (every observation with its
          evidence and review status), Coverage (what each rule checked) and Run (versions and input digests of this run).
        </p>
      )}
    </>
  );
}

export function DraftLetterPage() {
  return <ExportPage kind="letter" />;
}

export function WorkbookPreviewPage() {
  return <ExportPage kind="workbook" />;
}
