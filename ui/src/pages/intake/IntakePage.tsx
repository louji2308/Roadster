import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { createProject, importProject, runProject, uploadPackage } from '../../api/client';
import type { JobResponse, Project } from '../../api/types';
import { rememberWorkspace } from '../../api/workspace';
import { StatePanel } from '../../components/kit';
import { TemplateDataContext, type TemplateData } from '../../design/templateData';
import { modeLabel, watermarkMode } from '../landing/template/chrome';
import { messageOf, useServerMeta } from '../landing/template/serverState';
import { AddPackageScreen, IdentifyScreen, ReviewScreen } from './IntakeEntryScreens';
import { ProcessingScreen, RunPausedScreen } from './IntakeRunScreens';
import {
  EMPTY_DRAFT,
  buildProject,
  importBody,
  parseChainage,
  waitForJob,
  type IntakeDraft,
} from './intakeModel';

type Step = 'identify' | 'package' | 'review' | 'processing' | 'paused';

const STEPS: readonly Step[] = ['identify', 'package', 'review', 'processing', 'paused'];

function parseStep(value: string | null): Step {
  return STEPS.find((step) => step === value) ?? 'identify';
}

export function IntakePage() {
  const [params, setParams] = useSearchParams();
  const step = parseStep(params.get('step'));
  const meta = useServerMeta();
  const mode = modeLabel(meta);
  const watermark = watermarkMode(meta);

  const [draft, setDraft] = useState<IntakeDraft>(EMPTY_DRAFT);
  const [project, setProject] = useState<Project | null>(null);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  const goTo = (next: Step) => setParams({ step: next });
  const patch = (next: Partial<IntakeDraft>) => setDraft((current) => ({ ...current, ...next }));

  const chainage = parseChainage(draft.chainage);
  const chainageError = draft.chainage.trim() !== '' && !chainage.ok
    ? 'Chainage must read like 0+000 – 5+000.'
    : null;

  // Template sample copy on these screens shows this workspace's code, or an em dash before one exists.
  const templateData: TemplateData = { projectCode: project?.code ?? null, firstFindingId: null };

  async function createWorkspace() {
    if (meta.status !== 'ready' || !chainage.ok || draft.code.trim() === '') return;
    setBusy(true);
    setError(null);
    try {
      const created = await createProject(buildProject(draft, meta.value.mode, chainage.limits));
      if (!alive.current) return;
      rememberWorkspace(created.id);
      setProject(created);
      goTo('package');
    } catch (caught) {
      if (alive.current) setError(messageOf(caught));
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  async function startReading() {
    if (!project) {
      setError('Create the workspace before starting a reading.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      if (draft.source === 'zip') {
        if (!zipFile) {
          setError('Choose a zip package before starting a reading.');
          return;
        }
        await uploadPackage(project.id, zipFile);
        if (!alive.current) return;
        setJob(null);
        goTo('processing');
      } else {
        const imported = await importProject(project.id, importBody(draft));
        if (!alive.current) return;
        setJob(null);
        goTo('processing');
        const importJob = await waitForJob(imported.job_id, setJob, () => alive.current);
        if (!importJob || importJob.status === 'FAILED') {
          if (importJob) goTo('paused');
          return;
        }
      }
      const run = await runProject(project.id);
      if (!alive.current) return;
      const runJob = await waitForJob(run.job_id, setJob, () => alive.current);
      if (runJob?.status === 'FAILED') goTo('paused');
    } catch (caught) {
      if (alive.current) setError(messageOf(caught));
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  const needsWorkspace = (step === 'package' || step === 'review') && project === null;

  return (
    <TemplateDataContext.Provider value={templateData}>
      <div className="tpl-stage">
        {meta.status === 'error' && (
          <div className="page band--white">
            <StatePanel kind="error" title="API unreachable" text={meta.message} />
          </div>
        )}
        {needsWorkspace ? (
          <div className="page band--white">
            <StatePanel
              kind="empty"
              title="No workspace yet"
              text="Identify the project before adding the package."
              actionLabel="Start at Identify"
              onAction={() => goTo('identify')}
            />
          </div>
        ) : step === 'identify' ? (
          <IdentifyScreen
            mode={mode}
            watermark={watermark}
            draft={draft}
            onDraft={patch}
            busy={busy}
            error={error}
            chainageError={chainageError}
            canContinue={meta.status === 'ready' && draft.code.trim() !== '' && chainage.ok && !busy}
            onContinue={createWorkspace}
          />
        ) : step === 'package' ? (
          <AddPackageScreen
            mode={mode}
            watermark={watermark}
            draft={draft}
            onDraft={patch}
            busy={busy}
            error={error}
            onContinue={() => goTo('review')}
            onBack={() => goTo('identify')}
            onZipFile={setZipFile}
          />
        ) : step === 'review' ? (
          <ReviewScreen
            mode={mode}
            watermark={watermark}
            draft={draft}
            onDraft={patch}
            busy={busy}
            error={error}
            onStart={startReading}
            onBack={() => goTo('package')}
          />
        ) : step === 'processing' ? (
          <ProcessingScreen
            mode={mode}
            watermark={watermark}
            draft={draft}
            project={project}
            job={job}
            error={error}
          />
        ) : (
          <RunPausedScreen
            mode={mode}
            watermark={watermark}
            draft={draft}
            project={project}
            job={job}
            error={error}
            busy={busy}
            onResume={startReading}
          />
        )}
      </div>
    </TemplateDataContext.Provider>
  );
}
