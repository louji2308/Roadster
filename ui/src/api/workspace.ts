import type { ApiError, DocumentTypeRequest, PackageFile, Project } from './types';

/** Id of the retired seeded demo workspace. The API no longer creates it; only the accuracy lookup still excludes it. */
export const DEMO_PROJECT_ID = 'SYN-PROJECT-01';

export const NOT_RUN_COPY = 'This workspace has no processed run yet, so nothing is shown for it.';

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000';

const ACTIVE_KEY = 'roadster.activeWorkspace';

/** Remembers the workspace the user created so every screen follows it, not the first project. */
export function rememberWorkspace(projectId: string): void {
  try {
    window.sessionStorage.setItem(ACTIVE_KEY, projectId);
  } catch {
    // Storage is unavailable (private mode); screens fall back to the first project.
  }
}

export function pickWorkspace(items: readonly Project[]): Project | null {
  let remembered: string | null = null;
  try {
    remembered = window.sessionStorage.getItem(ACTIVE_KEY);
  } catch {
    remembered = null;
  }
  return items.find((item) => item.id === remembered) ?? items[0] ?? null;
}

/** The API answers NOT_RUN (409) for a workspace with no recorded run; the client keeps the code as a prefix. */
export function isNotRunMessage(message: string | null | undefined): boolean {
  return typeof message === 'string' && message.startsWith('NOT_RUN:');
}

/** Confirms the document type of one readable file in the stored package. Rejects with "CODE: message". */
export async function setPackageFileType(
  projectId: string,
  path: string,
  type: DocumentTypeRequest['type'],
): Promise<PackageFile> {
  const body: DocumentTypeRequest = { type };
  const encodedPath = path.split('/').map((part) => encodeURIComponent(part)).join('/');
  const response = await fetch(
    `${API_BASE}/api/projects/${encodeURIComponent(projectId)}/package/files/${encodedPath}/type`,
    {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    },
  );
  if (!response.ok) {
    throw new Error(await errorText(response));
  }
  return (await response.json()) as PackageFile;
}

async function errorText(response: Response): Promise<string> {
  try {
    const detail = (await response.json()) as ApiError;
    if (detail.code && detail.message) return `${detail.code}: ${detail.message}`;
  } catch {
    // Not JSON: fall through to the status line.
  }
  return `HTTP_ERROR: the request failed with ${response.status}`;
}
