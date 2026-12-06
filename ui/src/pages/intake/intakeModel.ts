import { getJob } from '../../api/client';
import type { JobResponse, Project } from '../../api/types';

export type PackageSource = 'synthetic' | 'zip' | 'local';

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

export const STAGES = ['Received', 'Typed', 'Read', 'Aligned', 'Compared', 'Challenged', 'Ready'] as const;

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

export function packageDescription(draft: IntakeDraft): string {
  if (draft.source === 'zip') return draft.zipName;
  return draft.source === 'synthetic' ? `Synthetic package, seed ${SYNTHETIC_SEED}` : draft.localPath.trim();
}

export interface StageProgress {
  done: number;
  percent: number;
  finished: boolean;
}

/** Stage position from the server's percent. Stages are shown as reported, never estimated. */
export function stageProgress(job: JobResponse | null): StageProgress {
  if (!job) return { done: 0, percent: 0, finished: false };
  if (job.status === 'COMPLETED') return { done: STAGES.length, percent: 100, finished: true };
  const percent = Math.min(100, Math.max(0, job.progress.percent));
  const done = Math.min(STAGES.length - 1, Math.floor((percent / 100) * STAGES.length));
  return { done, percent: Math.round(percent), finished: false };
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
