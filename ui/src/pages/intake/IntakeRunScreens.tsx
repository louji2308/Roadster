import { Link } from 'react-router-dom';
import type { JobResponse, Project } from '../../api/types';
import { TemplateScreen } from '../landing/template/TemplateScreen';
import { chromeOverrides, type ModeLabel } from '../landing/template/chrome';
import type { TextOverrides } from '../landing/template/types';
import { processing } from '../landing/template/screens/processing-dpr';
import { runPaused } from '../landing/template/screens/run-paused';
import {
  NOT_REPORTED,
  STAGES,
  formatChainage,
  stageLabel,
  stageProgress,
  type IntakeDraft,
} from './intakeModel';

const STAGE_IDS = ['t21', 't23', 't24', 't25', 't26', 't27', 't28'] as const;

/** The three stage rows of the sheet: label, state and output span ids. */
const ROWS = [
  { label: 't32', state: 't37', output: 't42' },
  { label: 't33', state: 't38', output: 't43' },
  { label: 't34', state: 't39', output: 't44' },
] as const;

interface RunProps {
  mode: ModeLabel;
  watermark?: 'SYNTHETIC';
  draft: IntakeDraft;
  project: Project | null;
  job: JobResponse | null;
  error: string | null;
}

function labelOf(project: Project | null, draft: IntakeDraft): string {
  return project?.code ?? (draft.code.trim() || NOT_REPORTED);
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

function stateOf(index: number, done: number, running: boolean): string {
  if (index < done) return 'Complete';
  if (running && index === done) return 'Reading';
  return 'Queued';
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
  const rowStart = Math.min(Math.max(progress.done - 1, 0), STAGES.length - ROWS.length);
  const text: TextOverrides = {
    ...chromeOverrides(processing, mode, label),
    t5: null,
    t6: <Link to="/intake?step=review">Package</Link>,
    t7: <Link to="/workbench">Observations</Link>,
    t8: <Link to="/spine">Chainage</Link>,
    t9: `${label}   /   LOCAL RUN`,
    t11: job === null
      ? 'No run has started yet. Start a reading from the review step.'
      : progress.finished
        ? 'The run is complete. Findings are ready for officer review.'
        : 'The run reads the package in stages. Progress is reported by the job.',
    t13: <Link to="/accuracy">Assurance</Link>,
    t14: <Link to="/exports">Reports</Link>,
    t18: <Link to="/coverage">Coverage</Link>,
    t19: <Link to="/rules">Rules</Link>,
    t20: job === null
      ? 'PROCESS LINE    /    NOT STARTED'
      : progress.finished
        ? 'PROCESS LINE    /    COMPLETE'
        : `PROCESS LINE    /    ACTIVE STAGE ${pad(progress.done + 1)} OF ${STAGES.length}`,
    t22: ends ? ends[0] : null,
    t29: ends ? ends[1] : null,
    t35: progress.finished
      ? <Link to="/workbench">View completed run →</Link>
      : <span aria-disabled="true">View completed run →</span>,
    t40: <Link to="/intake?step=review">Inspect package</Link>,
    t45: null,
    t46: 'PROGRESS',
    t47: job === null ? NOT_REPORTED : `${progress.percent}%`,
    t48: job === null ? NOT_REPORTED : `Stage reported by the run: ${stageLabel(job.progress.stage)}`,
    t49: null,
  };
  STAGE_IDS.forEach((id, index) => {
    text[id] = running && index === progress.done
      ? <span className="tpl-active">{STAGES[index]}</span>
      : STAGES[index];
  });
  ROWS.forEach((row, offset) => {
    const index = rowStart + offset;
    text[row.label] = STAGES[index];
    text[row.state] = stateOf(index, progress.done, running);
    text[row.output] = NOT_REPORTED;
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
  const label = labelOf(project, draft);
  const failed = job?.status === 'FAILED';
  const failure = job?.error ?? null;
  const text: TextOverrides = {
    ...chromeOverrides(runPaused, mode, label),
    t5: null,
    t6: <Link to="/intake?step=review">Package</Link>,
    t7: <Link to="/workbench">Observations</Link>,
    t8: <Link to="/spine">Chainage</Link>,
    t9: `${label}   /   ${failed ? 'RUN FAILED' : 'NO FAILED RUN'}`,
    t10: failed ? 'Reading stopped' : 'Nothing to show',
    t11: failed
      ? 'The run stopped at the stage shown below.'
      : 'No run has failed for this workspace.',
    t13: <Link to="/accuracy">Assurance</Link>,
    t14: <Link to="/exports">Reports</Link>,
    t18: <Link to="/coverage">Coverage</Link>,
    t19: <Link to="/rules">Rules</Link>,
    t20: 'FAILED STAGE',
    t21: job && failed ? `${stageLabel(job.progress.stage)}   /   ${Math.round(job.progress.percent)}%` : NOT_REPORTED,
    t22: failure ? `${failure.code}: ${failure.message}` : NOT_REPORTED,
    t23: (
      <button type="button" onClick={onResume} disabled={busy}>
        Start again →
      </button>
    ),
    t24: null,
  };
  return (
    <TemplateScreen id="intake-paused" label="Run failed" spec={runPaused} text={text} mode={watermark}>
      <p className="tpl-alert" style={{ left: 107, top: 580, color: '#50605a' }}>
        Starting again runs the whole package from the beginning.
      </p>
      <AlertLine error={error} top={640} />
    </TemplateScreen>
  );
}
