import { Link } from 'react-router-dom';
import type { JobResponse, Project } from '../../api/types';
import { TemplateScreen } from '../landing/template/TemplateScreen';
import { chromeOverrides, type ModeLabel } from '../landing/template/chrome';
import type { TextOverrides } from '../landing/template/types';
import { processing } from '../landing/template/screens/processing-dpr';
import { runPaused } from '../landing/template/screens/run-paused';
import { STAGES, formatChainage, stageProgress, type IntakeDraft } from './intakeModel';

const STAGE_IDS = ['t21', 't23', 't24', 't25', 't26', 't27', 't28'] as const;
const ROW_STATE_IDS = ['t37', 't38', 't39'] as const;
const ROW_OUTPUT_IDS = ['t42', 't43', 't44'] as const;

interface RunProps {
  mode: ModeLabel;
  watermark?: 'SYNTHETIC';
  draft: IntakeDraft;
  project: Project | null;
  job: JobResponse | null;
  error: string | null;
}

function labelOf(project: Project | null, draft: IntakeDraft): string {
  return project?.code ?? (draft.code.trim() || 'No project yet');
}

function chainageEnds(project: Project | null): [string, string] | null {
  const limits = project?.chainage_limits_m;
  if (!Array.isArray(limits) || limits.length !== 2) return null;
  if (typeof limits[0] !== 'string' || typeof limits[1] !== 'string') return null;
  return [formatChainage(limits[0]), formatChainage(limits[1])];
}

function pad(value: number): string {
  return value.toString().padStart(2, '0');
}

function Tab({ to, children }: { to: string; children: string }) {
  return <Link to={to}>{children}</Link>;
}

function AlertLine({ error, top }: { error: string | null; top: number }) {
  if (!error) return null;
  return (
    <p role="alert" className="tpl-alert" style={{ left: 90, top }}>
      {error}
    </p>
  );
}

export function ProcessingScreen({ mode, watermark, draft, project, job, error }: RunProps) {
  const progress = stageProgress(job);
  const label = labelOf(project, draft);
  const running = job !== null && !progress.finished;
  const ends = chainageEnds(project);
  const text: TextOverrides = {
    ...chromeOverrides(processing, mode, label),
    t7: <Tab to="/workbench">Observations</Tab>,
    t8: <Tab to="/spine">Chainage</Tab>,
    t9: `${label}   /   LOCAL RUN`,
    t11: job === null
      ? 'No run has started yet. Start a reading from the review step.'
      : progress.finished
        ? 'Extraction is complete. Findings are ready for officer review.'
        : undefined,
    t13: <Tab to="/accuracy">Assurance</Tab>,
    t18: <Tab to="/coverage">Coverage</Tab>,
    t19: <Tab to="/rules">Rules</Tab>,
    t20: job === null
      ? 'PROCESS LINE    /    NOT STARTED'
      : progress.finished
        ? 'PROCESS LINE    /    COMPLETE'
        : `PROCESS LINE    /    ACTIVE STAGE ${pad(progress.done + 1)} OF ${STAGES.length}`,
    t22: ends ? ends[0] : null,
    t29: ends ? ends[1] : null,
    t35: progress.finished
      ? <Link to="/workbench">View completed run   →</Link>
      : <span aria-disabled="true">View completed run   →</span>,
    t40: progress.finished
      ? <Link to="/workbench">Inspect package</Link>
      : <span aria-disabled="true">Inspect package</span>,
    t45: <span aria-disabled="true" title="Pausing is not part of the API contract">Pause reading</span>,
    t47: job === null ? '—' : `${progress.percent}%`,
    t48: 'Progress reported by the run job.',
    t49: `${label}    /    SHEET 07`,
  };
  STAGE_IDS.forEach((id, index) => {
    text[id] = running && index === progress.done
      ? <span className="tpl-active">{STAGES[index]}</span>
      : STAGES[index];
  });
  ROW_STATE_IDS.forEach((id, index) => {
    text[id] = progress.finished || index < progress.done
      ? 'Complete'
      : running && index === progress.done
        ? 'Reading'
        : 'Queued';
  });
  ROW_OUTPUT_IDS.forEach((id, index) => {
    text[id] = running && index === progress.done ? job?.progress.stage ?? '—' : '—';
  });
  return (
    <TemplateScreen id="intake-processing" label="Processing DPR" spec={processing} text={text} mode={watermark}>
      {job === null && (
        <p role="status" className="tpl-alert" style={{ left: 90, top: 862, color: '#50605a' }}>
          Nothing is running for this workspace.
        </p>
      )}
      <AlertLine error={error} top={862} />
    </TemplateScreen>
  );
}

interface PausedProps extends RunProps {
  busy: boolean;
  onResume: () => void;
}

export function RunPausedScreen({ mode, watermark, draft, project, job, error, busy, onResume }: PausedProps) {
  const progress = stageProgress(job);
  const label = labelOf(project, draft);
  const text: TextOverrides = {
    ...chromeOverrides(runPaused, mode, label),
    t7: <Tab to="/workbench">Observations</Tab>,
    t8: <Tab to="/spine">Chainage</Tab>,
    t9: `${label}   /   PROCESSING PAUSED`,
    t11: 'The last reported stage is shown below.',
    t13: <Tab to="/accuracy">Assurance</Tab>,
    t18: <Tab to="/coverage">Coverage</Tab>,
    t19: <Tab to="/rules">Rules</Tab>,
    t21: job === null ? 'No checkpoint reported' : `${job.progress.stage} · ${progress.percent}%`,
    t22: job?.error?.message ?? (job === null ? 'No paused run.' : 'The run stopped without a message.'),
    t23: (
      <button type="button" onClick={onResume} disabled={busy}>
        Resume reading   →
      </button>
    ),
    t24: `${label}    /    SHEET 32`,
  };
  return (
    <TemplateScreen id="intake-paused" label="Run paused" spec={runPaused} text={text} mode={watermark}>
      <p className="tpl-alert" style={{ left: 107, top: 580, color: '#50605a' }}>
        Resuming starts the local job again from the beginning.
      </p>
      <AlertLine error={error} top={640} />
    </TemplateScreen>
  );
}
