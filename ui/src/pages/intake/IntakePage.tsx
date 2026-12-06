import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getJob, importProject, listProjects, runProject } from '../../api/client';
import type { JobResponse, Project } from '../../api/types';
import { Button, StampBand, StatePanel } from '../../components/kit';

function waitForJob(jobId: string, onUpdate: (job: JobResponse) => void): Promise<JobResponse> {
  return new Promise((resolve, reject) => {
    const tick = () => {
      getJob(jobId)
        .then((job) => {
          onUpdate(job);
          if (job.status === 'COMPLETED') resolve(job);
          else if (job.status === 'FAILED') reject(new Error(job.error?.message ?? 'Job failed'));
          else window.setTimeout(tick, 800);
        })
        .catch(reject);
    };
    tick();
  });
}

export function IntakePage() {
  const [project, setProject] = useState<Project | null>(null);
  const [loadingProject, setLoadingProject] = useState(true);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listProjects()
      .then((resp) => setProject(resp.items[0] ?? null))
      .catch((e: unknown) => setError(e instanceof Error ? e.message : 'API unreachable'))
      .finally(() => setLoadingProject(false));
  }, []);

  async function start() {
    if (!project) return;
    setError(null);
    setDone(false);
    setRunning(true);
    try {
      const imported = await importProject(project.id, { synthetic_seed: 0 });
      await waitForJob(imported.job_id, setJob);
      const run = await runProject(project.id);
      await waitForJob(run.job_id, setJob);
      setDone(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Run failed');
    } finally {
      setRunning(false);
    }
  }

  if (loadingProject) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <StatePanel kind="loading" title="Connecting" text="Looking for a project on the API." />
        </div>
      </section>
    );
  }

  if (!project) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <StatePanel
            kind={error ? 'error' : 'empty'}
            title={error ? 'API unreachable' : 'No project yet'}
            text={error ?? 'Create a project before starting a run.'}
          />
        </div>
      </section>
    );
  }

  return (
    <section className="page band--white" aria-labelledby="intake-title">
      <div className="page__inner">
        <header>
          <h1 id="intake-title" className="section-title">Intake</h1>
          <p className="muted">
            Project {project.code} · synthetic seed 0. Local document import is not available in this view.
          </p>
        </header>

        <div className="workbench-actions">
          <Button disabled={running} onClick={start}>
            {running ? 'Running' : 'Start synthetic run'}
          </Button>
        </div>

        {job && (
          <section aria-live="polite" aria-label="Run progress">
            <p>
              Stage: {job.progress.stage} · {job.progress.percent}%
            </p>
            <progress max={100} value={job.progress.percent}>{job.progress.percent}%</progress>
          </section>
        )}

        {error && <StatePanel kind="error" title="Run did not finish" text={error} />}

        {done && (
          <section>
            <p>Run complete. Findings are ready for officer review.</p>
            <Link to="/workbench">Open workbench</Link>
          </section>
        )}

        <StampBand />
      </div>
    </section>
  );
}

export default IntakePage;
