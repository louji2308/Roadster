import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { createProject, getPackage, listProjects, runProject, uploadPackage } from '../../api/client';
import type { JobResponse, PackageFile, PackageManifest, Project } from '../../api/types';
import { pickWorkspace, rememberWorkspace, setPackageFileType } from '../../api/workspace';
import { StatePanel } from '../../components/kit';
import { modeLabel } from '../landing/template/chrome';
import { messageOf, useServerMeta } from '../landing/template/serverState';
import { AddPackageScreen, IdentifyScreen, ReviewScreen } from './IntakeEntryScreens';
import { ProcessingScreen, RunPausedScreen } from './IntakeRunScreens';
import {
  EMPTY_DRAFT,
  buildProject,
  draftFromProject,
  loadDraft,
  parseChainage,
  saveDraft,
  typeLabel,
  waitForJob,
  type DocType,
  type IntakeDraft,
} from './intakeModel';
import './intake.css';

type Step = 'identify' | 'package' | 'review' | 'processing' | 'paused';

const STEPS: readonly Step[] = ['identify', 'package', 'review', 'processing', 'paused'];

function parseStep(value: string | null): Step | null {
  return STEPS.find((step) => step === value) ?? null;
}

export function IntakePage({ active }: { active: boolean }) {
  const location = useLocation();
  const navigate = useNavigate();
  const requestedStep = parseStep(new URLSearchParams(location.search).get('step'));
  const wantsNew = new URLSearchParams(location.search).get('new') === '1';
  const [entryStep] = useState(requestedStep);
  // A visit to Intake that names no step, or asks for a new workspace, starts at a blank Identify form.
  // A stored workspace is reopened only by a link that names its step (for example ?step=review).
  const [startsBlank] = useState(wantsNew || requestedStep === null);
  const [step, setStep] = useState<Step>(entryStep ?? 'identify');
  const route = useRef({ active, navigate });
  const meta = useServerMeta();
  const mode = modeLabel(meta);

  const [draft, setDraft] = useState<IntakeDraft>(() => (startsBlank ? { ...EMPTY_DRAFT } : loadDraft()));
  const [project, setProject] = useState<Project | null>(null);
  const [zipFiles, setZipFiles] = useState<File[]>([]);
  const [manifest, setManifest] = useState<PackageManifest | null>(null);
  const [typeNotice, setTypeNotice] = useState<string | null>(null);
  const [uploadFraction, setUploadFraction] = useState<number | null>(null);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const alive = useRef(true);

  useLayoutEffect(() => {
    const stayedInIntake = route.current.active && active;
    route.current = { active, navigate };
    // Back and Forward within Intake can revisit a step. Returning from another page resumes it.
    if (stayedInIntake && requestedStep !== null) setStep(requestedStep);
  }, [active, location.key, navigate, requestedStep]);

  const goTo = useCallback((next: Step, replace = false) => {
    setStep(next);
    // A job or upload can finish while another page is open. Keep that page in place.
    if (route.current.active) route.current.navigate(`/intake?step=${next}`, { replace });
  }, []);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  // Keep the typed draft in this tab, so a move to another screen and back shows the same values.
  useEffect(() => {
    saveDraft(draft);
  }, [draft]);

  // "New workspace" while Intake is already open: forget the open workspace and return to a blank Identify form.
  useLayoutEffect(() => {
    if (!active || !wantsNew) return;
    setDraft({ ...EMPTY_DRAFT });
    setProject(null);
    setManifest(null);
    setZipFiles([]);
    setJob(null);
    setError(null);
    setTypeNotice(null);
    setUploadFraction(null);
    setStep('identify');
    navigate('/intake?step=identify', { replace: true });
  }, [active, wantsNew, location.key, navigate]);

  // When a link names a step after Identify, restore the selected workspace the browser has.
  useEffect(() => {
    if (project !== null || entryStep === null || entryStep === 'identify') return;
    let pending = true;
    listProjects()
      .then((listed) => {
        if (!pending) return;
        const found = pickWorkspace(listed.items);
        if (found === null) return;
        rememberWorkspace(found.id);
        setProject(found);
        // Keep what the officer already typed for this workspace; fill the rest from the server.
        setDraft((current) => (current.code.trim() === found.code ? current : draftFromProject(found)));
      })
      .catch((caught: unknown) => {
        if (pending) setError(messageOf(caught));
      });
    return () => {
      pending = false;
    };
  }, [entryStep, project]);

  // The package lives on the server, so a stored one is reopened instead of uploaded again.
  useEffect(() => {
    if (project === null) return;
    let active = true;
    getPackage(project.id)
      .then((stored) => {
        if (!active) return;
        setManifest(stored);
      })
      .catch((caught: unknown) => {
        if (!active) return;
        const missing = caught instanceof Error && caught.message.startsWith('NO_PACKAGE:');
        if (!missing) setError(messageOf(caught));
      });
    return () => {
      active = false;
    };
  }, [project]);

  const patch = (next: Partial<IntakeDraft>) => setDraft((current) => ({ ...current, ...next }));

  const chainage = parseChainage(draft.chainage);
  const chainageError = draft.chainage.trim() !== '' && !chainage.ok ? chainage.message : null;

  function chooseZip(files: File[]) {
    setZipFiles(files);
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
      setManifest(null);
      setZipFiles([]);
      setJob(null);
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
    if (zipFiles.length === 0) {
      setError('Choose a zip file first.');
      return;
    }
    setBusy(true);
    setError(null);
    setUploadFraction(0);
    try {
      const uploaded = await uploadPackage(project.id, zipFiles, (fraction) => {
        if (alive.current) setUploadFraction(fraction);
      });
      const stored = await getPackage(project.id).catch(() => uploaded);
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
        : {
          ...current,
          files: current.files.map((item) => (item.path === updated.path
            ? { ...updated, page_count: updated.page_count ?? item.page_count }
            : item)),
        });
      setTypeNotice(`${updated.path} is now ${typeLabel(updated.document_type)}. Run again to apply this type.`);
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

  const zipNames = zipFiles.map((file) => file.name);
  const needsWorkspace = (step === 'package' || step === 'review') && project === null;

  return (
    <>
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
          draft={draft}
          busy={busy}
          error={error}
          zipNames={zipNames}
          manifest={manifest}
          uploadFraction={uploadFraction}
          onChooseZip={chooseZip}
          onContinue={addPackage}
          onBack={() => goTo('identify')}
        />
      ) : step === 'review' ? (
        <ReviewScreen
          mode={mode}
          draft={draft}
          onDraft={patch}
          busy={busy}
          error={error}
          zipNames={zipNames}
          manifest={manifest}
          typeNotice={typeNotice}
          onSetType={setFileType}
          onStart={startReading}
          onBack={() => goTo('package')}
        />
      ) : step === 'processing' ? (
        <ProcessingScreen
          draft={draft}
          project={project}
          job={job}
          error={error}
          starting={busy && job === null}
        />
      ) : (
        <RunPausedScreen
          draft={draft}
          project={project}
          job={job}
          error={error}
          busy={busy}
          onResume={startReading}
        />
      )}
    </>
  );
}
