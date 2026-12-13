import { Link } from 'react-router-dom';
import type { JobResponse, Project } from '../../api/types';
import {
  NOT_REPORTED,
  STAGES,
  formatChainage,
  stageLabel,
  stageProgress,
  type IntakeDraft,
} from './intakeModel';
import { IntakeStep } from './IntakeStep';

interface RunProps {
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

function stateOf(index: number, done: number, running: boolean): string {
  if (index < done) return 'Complete';
  if (running && index === done) return 'Reading';
  return 'Queued';
}

function AlertLine({ error }: { error: string | null }) {
  if (!error) return null;
  return <p role="alert" className="intake-alert">{error}</p>;
}

export function ProcessingScreen({ draft, project, job, error }: RunProps) {
  const progress = stageProgress(job);
  const label = labelOf(project, draft);
  const running = job !== null && !progress.finished;
  const ends = chainageEnds(project);
  return (
    <IntakeStep label="Processing DPR">
      <p className="muted">Project {label}</p>
      <p>
        {job === null
          ? 'No run has started yet. Start a reading from the review step.'
          : progress.finished
            ? 'The run is complete. Findings are ready for officer review.'
            : 'The run reads the package in stages. Progress is reported by the job.'}
      </p>
      {ends && <p className="muted">Chainage {ends[0]} to {ends[1]}</p>}
      {job === null && (
        <p role="status" className="muted">
          Nothing is running for this workspace.
        </p>
      )}
      <dl className="intake-summary">
        <dt>Progress</dt>
        <dd>{job === null ? NOT_REPORTED : `${progress.percent}%`}</dd>
        <dt>Stage</dt>
        <dd>{job === null ? NOT_REPORTED : `Stage reported by the run: ${stageLabel(job.progress.stage)}`}</dd>
      </dl>
      <ol className="intake-stages">
        {STAGES.map((stage, index) => (
          <li key={stage} aria-current={running && index === progress.done ? 'step' : undefined}>
            {stage}: {stateOf(index, progress.done, running)}
          </li>
        ))}
      </ol>
      <nav className="intake-nav" aria-label="Run">
        <Link to="/intake?step=review">Package</Link>
        <Link to="/workbench">Observations</Link>
        <Link to="/accuracy">Assurance</Link>
        <Link to="/exports">Reports</Link>
        <Link to="/coverage">Coverage</Link>
        <Link to="/rules">Rules</Link>
        {progress.finished ? (
          <Link to="/workbench">View completed run</Link>
        ) : (
          <span aria-disabled="true">View completed run</span>
        )}
      </nav>
      <div className="intake-actions">
        <Link className="btn btn--ghost" to="/intake?step=review">Back</Link>
      </div>
      <AlertLine error={error} />
    </IntakeStep>
  );
}

interface PausedProps extends RunProps {
  busy: boolean;
  onResume: () => void;
}

export function RunPausedScreen({ draft, project, job, error, busy, onResume }: PausedProps) {
  const label = labelOf(project, draft);
  const failed = job?.status === 'FAILED';
  const failure = job?.error ?? null;
  return (
    <IntakeStep label="Run failed">
      <p className="muted">Project {label}</p>
      <p>{failed ? 'The run stopped at the stage shown below.' : 'No run has failed for this workspace.'}</p>
      <dl className="intake-summary">
        <dt>Failed stage</dt>
        <dd>{job && failed ? `${stageLabel(job.progress.stage)} / ${Math.round(job.progress.percent)}%` : NOT_REPORTED}</dd>
        <dt>Error</dt>
        <dd>{failure ? `${failure.code}: ${failure.message}` : NOT_REPORTED}</dd>
      </dl>
      <p className="muted">Starting again runs the whole package from the beginning.</p>
      <AlertLine error={error} />
      <div className="intake-actions">
        <button type="button" className="btn btn--filled" onClick={onResume} disabled={busy}>
          Start again
        </button>
        <Link className="btn btn--ghost" to="/intake?step=review">Back</Link>
      </div>
    </IntakeStep>
  );
}
