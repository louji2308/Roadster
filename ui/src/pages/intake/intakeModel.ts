import { getJob } from '../../api/client';
import type { JobResponse, PackageManifest, Project } from '../../api/types';

export type PackageSource = 'zip' | 'local' | 'synthetic';

export interface IntakeDraft {
  code: string;
  bidDate: string;
  chainage: string;
  source: PackageSource;
  localPath: string;
  zipName: string;
  confirmed: boolean;
}

export const EMPTY_DRAFT: IntakeDraft = {
  code: '',
  bidDate: '',
  chainage: '',
  source: 'synthetic',
  localPath: '',
  zipName: '',
  confirmed: false,
};

export const SYNTHETIC_SEED = 0;

/** The run's own steps, in the order the pipeline reports them (see roadster/workspace/run.py). */
export const STAGES = ['Ingest', 'Extract', 'Ledger', 'Engines', 'Skeptic', 'Store', 'Done'] as const;
const REPORTED_STAGES: readonly string[] = ['ingest', 'extract', 'ledger', 'engines', 'skeptic', 'store', 'done'];

const CHAINAGE_INPUT = /^\s*(\d+)\+(\d{3})\s*[–-]\s*(\d+)\+(\d{3})\s*$/;

/** Parses "0+000 – 5+000" into exact metre strings. Empty input means no limits. */
export function parseChainage(input: string): { ok: true; limits: [string, string] | null } | { ok: false } {
  if (input.trim() === '') return { ok: true, limits: null };
  const match = CHAINAGE_INPUT.exec(input);
  if (!match) return { ok: false };
  const start = BigInt(match[1]) * 1000n + BigInt(match[2]);
  const end = BigInt(match[3]) * 1000n + BigInt(match[4]);
  return { ok: true, limits: [start.toString(), end.toString()] };
}

/** Formats a metre value from the API as km+mmm without going through floats. */
export function formatChainage(metres: string): string {
  if (!/^\d+$/.test(metres)) return metres;
  const value = BigInt(metres);
  return `${value / 1000n}+${(value % 1000n).toString().padStart(3, '0')}`;
}

export function limitsText(limits: readonly [string, string] | null | undefined): string {
  if (!limits || limits.length !== 2) return '';
  return `${formatChainage(limits[0])} – ${formatChainage(limits[1])}`;
}

export function newProjectId(): string {
  const random = typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : Math.random().toString(36).slice(2);
  return `workspace-${random}`;
}

export function buildProject(
  draft: IntakeDraft,
  mode: Project['mode'],
  limits: [string, string] | null,
): Project {
  return {
    id: newProjectId(),
    code: draft.code.trim(),
    mode,
    bid_date: draft.bidDate || null,
    chainage_limits_m: limits,
  };
}

export function importBody(draft: IntakeDraft): { synthetic_seed: number } | { local_path: string } {
  return draft.source === 'synthetic'
    ? { synthetic_seed: SYNTHETIC_SEED }
    : { local_path: draft.localPath.trim() };
}

export function packageDescription(draft: IntakeDraft, zipName: string | null = null): string {
  if (draft.source === 'synthetic') return `Synthetic package, seed ${SYNTHETIC_SEED}`;
  if (draft.source === 'zip') return zipName ?? 'No zip chosen';
  return draft.localPath.trim();
}

/** Only a zip is stored by the upload; a folder or a synthetic seed is copied when the reading starts. */
export function needsImport(draft: IntakeDraft): boolean {
  return draft.source !== 'zip';
}

/** One line from what the server listed: counts from the manifest, never estimated here. */
export function manifestSummary(manifest: PackageManifest): string {
  const files = manifest.files.length;
  return `${files} ${files === 1 ? 'file' : 'files'} listed · ${manifest.readable} readable · ${manifest.not_read} not read`;
}

export function bytesText(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export interface StageProgress {
  done: number;
  percent: number;
  finished: boolean;
  /** The step the run reported last, as the pipeline names it; empty before the run starts. */
  reported: string;
}

/** The step the run reports now. Steps are shown as reported; nothing is estimated from a percent. */
export function stageProgress(job: JobResponse | null): StageProgress {
  if (!job) return { done: 0, percent: 0, finished: false, reported: '' };
  if (job.status === 'COMPLETED') {
    return { done: STAGES.length, percent: 100, finished: true, reported: 'done' };
  }
  const percent = Math.min(100, Math.max(0, job.progress.percent));
  const index = REPORTED_STAGES.indexOf(job.progress.stage);
  const done = index >= 0 ? index : 0;
  return { done, percent: Math.round(percent), finished: false, reported: job.progress.stage };
}

/** Polls a job until it completes or fails. Resolves null when the caller is gone. */
export async function waitForJob(
  jobId: string,
  onUpdate: (job: JobResponse) => void,
  isAlive: () => boolean,
): Promise<JobResponse | null> {
  for (;;) {
    if (!isAlive()) return null;
    const job = await getJob(jobId);
    if (!isAlive()) return null;
    onUpdate(job);
    if (job.status === 'COMPLETED' || job.status === 'FAILED') return job;
    await new Promise<void>((resolve) => window.setTimeout(resolve, 800));
  }
}
