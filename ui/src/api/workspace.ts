import type { Project } from './types';

/** The seeded demo workspace. Only it has a recorded run; see roadster/api/app.py. */
export const DEMO_PROJECT_ID = 'SYN-PROJECT-01';

export const NOT_RUN_COPY = 'This workspace has no processed run yet, so nothing is shown for it.';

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
