import { getJob } from '../../api/client';
import type { DocumentTypeRequest, JobResponse, PackageFile, PackageManifest, Project } from '../../api/types';

export type DocType = DocumentTypeRequest['type'];

export interface IntakeDraft {
  code: string;
  bidDate: string;
  chainage: string;
  confirmed: boolean;
}

export const EMPTY_DRAFT: IntakeDraft = {
  code: '',
  bidDate: '',
  chainage: '',
  confirmed: false,
};

/** Shown wherever the API or the draft does not provide a value. */
export const NOT_REPORTED = 'not reported';

/** The run's own steps, in the order the pipeline reports them (see roadster/workspace/run.py). */
export const STAGES = ['Ingest', 'Extract', 'Ledger', 'Engines', 'Skeptic', 'Store', 'Done'] as const;
const REPORTED_STAGES: readonly string[] = ['ingest', 'extract', 'ledger', 'engines', 'skeptic', 'store', 'done'];

export const POLL_INTERVAL_MS = 1000;

/** Document types an officer can confirm for a file. OTHER is the unconfirmed state, not a choice. */
export const DOC_TYPE_OPTIONS: readonly { value: DocType; label: string }[] = [
  { value: 'REPORT', label: 'DPR report' },
  { value: 'SCHEDULE_A', label: 'Schedule A' },
  { value: 'SCHEDULE_B', label: 'Schedule B' },
  { value: 'SCHEDULE_C', label: 'Schedule C' },
  { value: 'SCHEDULE_D', label: 'Schedule D' },
  { value: 'TCS_SCHEDULE', label: 'TCS schedule' },
  { value: 'DRAWING', label: 'Drawing' },
  { value: 'CURVE_WORKBOOK', label: 'Curve workbook' },
  { value: 'COST_WORKBOOK', label: 'Cost workbook' },
  { value: 'KMZ', label: 'KMZ' },
  { value: 'SLIDES', label: 'Slides' },
];

const CHAINAGE_INPUT = /^\s*(\d+)\+(\d{3})\s*(?:-|\u2013|to)\s*(\d+)\+(\d{3})\s*$/i;

/** Parses "0+000 to 5+000" into exact metre strings. Empty input means no limits. */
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

/** One line from what the server listed: counts from the manifest, never estimated here. */
export function manifestSummary(manifest: PackageManifest): string {
  const files = manifest.files.length;
  return `${files} ${files === 1 ? 'file' : 'files'} listed / ${manifest.readable} readable / ${manifest.not_read} not read`;
}

/** A readable file whose type the officer has not confirmed (the API keeps it as OTHER). */
export function isTypeUnconfirmed(file: PackageFile): boolean {
  return file.status === 'READABLE' && file.document_type === 'OTHER';
}

export function typeLabel(type: string | null | undefined): string {
  if (!type) return NOT_REPORTED;
  return DOC_TYPE_OPTIONS.find((option) => option.value === type)?.label ?? type;
}

/** The label of a stage as the pipeline reports it; an unknown name is shown as the API sent it. */
export function stageLabel(stage: string): string {
  const index = REPORTED_STAGES.indexOf(stage);
  if (index >= 0) return STAGES[index];
  return stage === '' ? NOT_REPORTED : stage;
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
}

/** The step the run reports now. Steps are shown as reported; nothing is estimated from a percent. */
export function stageProgress(job: JobResponse | null): StageProgress {
  if (!job) return { done: 0, percent: 0, finished: false };
  const percent = Math.round(Math.min(100, Math.max(0, job.progress.percent)));
  if (job.status === 'COMPLETED') {
    return { done: STAGES.length, percent, finished: true };
  }
  const index = REPORTED_STAGES.indexOf(job.progress.stage);
  return { done: index >= 0 ? index : 0, percent, finished: false };
}

/** Polls a job every second while it is QUEUED or RUNNING. Resolves with the final job, or null when the caller is gone. */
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
    if (job.status !== 'QUEUED' && job.status !== 'RUNNING') return job;
    await new Promise<void>((resolve) => window.setTimeout(resolve, POLL_INTERVAL_MS));
  }
}
