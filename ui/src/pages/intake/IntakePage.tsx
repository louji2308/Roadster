import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { createProject, runProject, uploadPackage } from '../../api/client';
import type { JobResponse, PackageFile, PackageManifest, Project } from '../../api/types';
import { rememberWorkspace, setPackageFileType } from '../../api/workspace';
import { StatePanel } from '../../components/kit';
import { TemplateDataContext, type TemplateData } from '../../design/templateData';
import { modeLabel, watermarkMode } from '../landing/template/chrome';
import { messageOf, useServerMeta } from '../landing/template/serverState';
import { AddPackageScreen, IdentifyScreen, ReviewScreen } from './IntakeEntryScreens';
import { ProcessingScreen, RunPausedScreen } from './IntakeRunScreens';
import {
  EMPTY_DRAFT,
  buildProject,
  parseChainage,
  typeLabel,
  waitForJob,
  type DocType,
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
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [manifest, setManifest] = useState<PackageManifest | null>(null);
  const [typeNotice, setTypeNotice] = useState<string | null>(null);
  const [uploadFraction, setUploadFraction] = useState<number | null>(null);
  const [job, setJob] = useState<JobResponse | null>(null);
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
    ? 'Chainage must read like 0+000 to 5+000.'
    : null;

  // The template's sample copy is replaced on every screen; the only live values are this workspace's code.
  const templateData: TemplateData = { projectCode: project?.code ?? null, firstFindingId: null };

  function chooseZip(file: File | null) {
    setZipFile(file);
    setManifest(null);
    setTypeNotice(null);
    setError(null);
  }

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

  /** The zip is uploaded now, so the server lists and checks it before the reading starts. */
  async function addPackage() {
    if (!project) {
      setError('Create the workspace before adding a package.');
      return;
    }
    if (manifest !== null) {
      goTo('review');
      return;
    }
    if (!zipFile) {
      setError('Choose a zip file first.');
      return;
    }
    setBusy(true);
    setError(null);
    setUploadFraction(0);
    try {
      const stored = await uploadPackage(project.id, zipFile, (fraction) => {
        if (alive.current) setUploadFraction(fraction);
      });
      if (!alive.current) return;
      setManifest(stored);
      goTo('review');
    } catch (caught) {
      if (alive.current) setError(messageOf(caught));
    } finally {
      if (alive.current) {
        setBusy(false);
        setUploadFraction(null);
      }
    }
  }

  async function setFileType(file: PackageFile, type: DocType) {
    if (!project) return;
    setBusy(true);
    setError(null);
    setTypeNotice(null);
    try {
      const updated = await setPackageFileType(project.id, file.path, type);
      if (!alive.current) return;
      setManifest((current) => current === null
        ? current
        : { ...current, files: current.files.map((item) => (item.path === updated.path ? updated : item)) });
      setTypeNotice(`${updated.path} is now ${typeLabel(updated.document_type)}. Start the reading again so the run uses this type.`);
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
    setJob(null);
    goTo('processing');
    try {
      const run = await runProject(project.id);
      if (!alive.current) return;
      const finished = await waitForJob(run.job_id, setJob, () => alive.current);
      if (finished?.status === 'FAILED') goTo('paused');
    } catch (caught) {
      if (alive.current) {
        setError(messageOf(caught));
        goTo('review');
      }
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  const zipName = zipFile?.name ?? null;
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
            busy={busy}
            error={error}
            zipName={zipName}
            manifest={manifest}
            uploadFraction={uploadFraction}
            onChooseZip={chooseZip}
            onContinue={addPackage}
            onBack={() => goTo('identify')}
          />
        ) : step === 'review' ? (
          <ReviewScreen
            mode={mode}
            watermark={watermark}
            draft={draft}
            onDraft={patch}
            busy={busy}
            error={error}
            zipName={zipName}
            manifest={manifest}
            typeNotice={typeNotice}
            onSetType={setFileType}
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
