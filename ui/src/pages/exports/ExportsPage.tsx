import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { downloadExport, getMeta, listFindings, listProjects } from '../../api/client';
import { isNotRunMessage, NOT_RUN_COPY, pickWorkspace } from '../../api/workspace';
import type { Anchor, Finding, Project } from '../../api/types';
import { StatePanel, Watermark } from '../../components/kit';
import type { DataMode } from '../../design/tokens';
import { LETTER_LAYOUT, REPORTS_LAYOUT, WORKBOOK_LAYOUT, type LayoutScreen } from './templateLayout';
import './exports.css';

type ExportScreen = 'reports' | 'letter' | 'workbook';
type Slots = Record<string, ReactNode>;

interface ExportData {
  project: Project | null;
  findings: Finding[];
  total: number;
  mode: DataMode;
}

type LoadState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'not-run' }
  | { status: 'ready'; data: ExportData };

const LAYOUTS: Record<ExportScreen, LayoutScreen> = {
  reports: REPORTS_LAYOUT,
  letter: LETTER_LAYOUT,
  workbook: WORKBOOK_LAYOUT,
};

const HEADER_CUT = 150;

const WORKBOOK_ROW_X = [100, 253, 368, 495, 651] as const;
const WORKBOOK_ROW_W = [110, 115, 127, 156, 400] as const;
const WORKBOOK_ROW_Y = 478;
const WORKBOOK_ROW_STEP = 65;
const WORKBOOK_ROWS = 4;

function useExportData(reloadKey: number): LoadState {
  const [state, setState] = useState<LoadState>({ status: 'loading' });

  useEffect(() => {
    let active = true;
    setState({ status: 'loading' });
    (async () => {
      try {
        const meta = await getMeta();
        const projects = await listProjects();
        const project = pickWorkspace(projects.items);
        if (!project) {
          if (active) setState({ status: 'ready', data: { project: null, findings: [], total: 0, mode: meta.mode } });
          return;
        }
        const response = await listFindings(project.id);
        if (active) {
          setState({
            status: 'ready',
            data: { project, findings: response.items, total: response.total, mode: response.mode },
          });
        }
      } catch (error) {
        if (active) {
          const message = error instanceof Error ? error.message : 'Unable to reach the server.';
          setState(isNotRunMessage(message) ? { status: 'not-run' } : { status: 'error', message });
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [reloadKey]);

  return state;
}

function humanise(value: string): string {
  const text = value.replace(/[_-]+/g, ' ').trim();
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function severityLabel(severity: string): string {
  return severity.charAt(0) + severity.slice(1).toLowerCase();
}

function anchorLabel(anchor: Anchor): string {
  const location = anchor.location;
  return 'page' in location
    ? `${anchor.doc_id} · p. ${location.page}`
    : `${anchor.doc_id} · ${location.sheet} ${location.cell}`;
}

function evidenceSummary(finding: Finding): string {
  return finding.evidence_pair.slice(0, 2).map(anchorLabel).join(' / ') || 'Not provided by the server';
}

function slotsFor(screen: ExportScreen, data: ExportData): Slots {
  const code = data.project?.code ?? '';
  const first = data.findings[0];
  const anchors = first?.evidence_pair ?? [];
  const count = data.total;
  const shared: Slots = {
    code,
    titleBlock: code,
    revision: anchors[0]?.revision ?? '—',
  };

  if (screen === 'reports') {
    return {
      ...shared,
      includedLine: `${count} ${count === 1 ? 'observation' : 'observations'} from this workspace's run`,
      obsTitle: first ? `01   ${humanise(first.family)}` : undefined,
      obsBody: first ? (
        <span className="exports-body" style={{ width: 546, lineHeight: '23px' }}>{first.observation_text}</span>
      ) : (
        'This run raised no observations.'
      ),
      revisionNote: 'Not provided by the server.',
    };
  }

  if (screen === 'letter') {
    return {
      ...shared,
      fileLine: code ? `${code} · draft review letter (.pdf)` : undefined,
      obsTitle: first ? `Observation 01 · ${humanise(first.family)}` : undefined,
      obsBody: first ? (
        <span className="exports-body" style={{ width: 860, lineHeight: '29px' }}>{first.observation_text}</span>
      ) : (
        'This run raised no observations.'
      ),
      evidenceA: anchors[0] ? `A   ${anchorLabel(anchors[0])}` : undefined,
      evidenceB: anchors[1] ? `B   ${anchorLabel(anchors[1])}` : undefined,
    };
  }

  return {
    ...shared,
    fileLine: code ? `${code} · observations and coverage (.xlsx)` : undefined,
  };
}

function Canvas({ layout, slots, mode, children }: { layout: LayoutScreen; slots: Slots; mode: DataMode; children?: ReactNode }) {
  return (
    <div className="watermark-host exports-canvas" style={{ width: 1440, height: layout.height - HEADER_CUT }}>
      <div className="exports-plane" style={{ top: -HEADER_CUT, width: 1440, height: layout.height }}>
        <svg
          className="exports-drawing"
          width={1440}
          height={layout.height}
          viewBox={`0 0 1440 ${layout.height}`}
          aria-hidden="true"
          focusable="false"
        >
          {layout.shapes.map(([fill, d], index) => (
            <path key={index} fill={fill} fillRule="nonzero" d={d} />
          ))}
        </svg>
        {layout.texts.map((text, index) => {
          const content = text.slot ? slots[text.slot] : text.text;
          if (content === undefined || content === null || content === '') return null;
          return (
            <span
              key={index}
              className="exports-text"
              style={{
                left: text.x,
                top: text.y,
                width: text.w,
                height: text.h,
                fontFamily: `'${text.font}', sans-serif`,
                fontSize: text.size,
                fontWeight: text.weight,
                color: text.color,
              }}
            >
              {content}
            </span>
          );
        })}
        {children}
      </div>
      <Watermark mode={mode} />
    </div>
  );
}

function WorkbookRows({ findings }: { findings: Finding[] }) {
  const rows = findings.slice(0, WORKBOOK_ROWS);
  return (
    <>
      {rows.map((finding, index) => {
        const top = WORKBOOK_ROW_Y + index * WORKBOOK_ROW_STEP;
        const cells: ReactNode[] = [
          finding.id,
          humanise(finding.family),
          severityLabel(finding.severity),
          humanise(finding.verdict),
          evidenceSummary(finding),
        ];
        return cells.map((cell, column) => (
          <span
            key={`${finding.id}-${column}`}
            className="exports-text exports-row"
            style={{ left: WORKBOOK_ROW_X[column], top, width: WORKBOOK_ROW_W[column] }}
          >
            {cell}
          </span>
        ));
      })}
      {findings.length > WORKBOOK_ROWS && (
        <span className="exports-text exports-more" style={{ left: 100, top: WORKBOOK_ROW_Y + WORKBOOK_ROWS * WORKBOOK_ROW_STEP }}>
          {`+ ${findings.length - WORKBOOK_ROWS} more confirmed observations in the workbook`}
        </span>
      )}
    </>
  );
}

function ExportButton({ projectId, kind, onError, left, top, width, height, label, children }: {
  projectId: string | null;
  kind: 'letter' | 'workbook';
  onError: (message: string) => void;
  left: number;
  top: number;
  width: number;
  height: number;
  label: string;
  children?: ReactNode;
}) {
  const [pending, setPending] = useState(false);
  const style = { left, top, width, height };
  if (!projectId) return <span className="exports-hotspot" style={style} aria-disabled="true" />;
  return (
    <button
      type="button"
      className="exports-hotspot"
      disabled={pending}
      aria-label={label}
      style={{ ...style, background: 'transparent', border: 0, padding: 0, cursor: 'pointer' }}
      onClick={() => {
        setPending(true);
        downloadExport(projectId, kind)
          .catch((caught: unknown) => onError(caught instanceof Error ? caught.message : 'the export could not be downloaded'))
          .finally(() => setPending(false));
      }}
    >
      {children}
    </button>
  );
}

function ExportsScreen({ screen }: { screen: ExportScreen }) {
  const [reloadKey, setReloadKey] = useState(0);
  const [exportError, setExportError] = useState<string | null>(null);
  const state = useExportData(reloadKey);
  const layout = LAYOUTS[screen];

  if (state.status === 'loading') {
    return (
      <div className="exports-page">
        <StatePanel kind="loading" title="Loading the export preview" text="Reading the confirmed observations from the server." />
      </div>
    );
  }

  if (state.status === 'not-run') {
    return (
      <div className="exports-page">
        <StatePanel kind="empty" title="Not run" text={NOT_RUN_COPY} />
      </div>
    );
  }

  if (state.status === 'error') {
    return (
      <div className="exports-page">
        <StatePanel
          kind="error"
          title="The export preview did not load"
          text={state.message}
          actionLabel="Try again"
          onAction={() => setReloadKey((key) => key + 1)}
        />
      </div>
    );
  }

  const { data } = state;
  const slots = slotsFor(screen, data);
  const projectId = data.project?.id ?? null;
  return (
    <div className="exports-page">
      {!data.project && (
        <StatePanel kind="empty" title="No projects available" text="Import a package before preparing exports." />
      )}
      {exportError && <StatePanel kind="error" title="Export not downloaded" text={exportError} />}
      <Canvas layout={layout} slots={slots} mode={data.mode}>
        {screen === 'reports' && (
          <>
            <ExportButton projectId={projectId} kind="letter" onError={setExportError} left={1056} top={492} width={240} height={48} label="Download letter (.pdf)" />
            <ExportButton projectId={projectId} kind="workbook" onError={setExportError} left={1056} top={558} width={250} height={48} label="Download workbook (.xlsx)" />
          </>
        )}
        {screen === 'workbook' && (
          <>
            <span className="exports-text exports-banner" style={{ left: 100, top: 392 }}>
              MACHINE-GENERATED — FOR OFFICER REVIEW
            </span>
            <WorkbookRows findings={data.findings} />
          </>
        )}
        {screen !== 'reports' && (
          <Link className="exports-hotspot" to="/exports" aria-label="Back to reports" style={{ left: 1005, top: 752, width: 170, height: 44 }} />
        )}
      </Canvas>
    </div>
  );
}

export function ExportsPage() {
  return <ExportsScreen screen="reports" />;
}

export function DraftLetterPage() {
  return <ExportsScreen screen="letter" />;
}

export function WorkbookPreviewPage() {
  return <ExportsScreen screen="workbook" />;
}
