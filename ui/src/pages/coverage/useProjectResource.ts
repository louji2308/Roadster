import { useEffect, useState } from 'react';
import { listProjects } from '../../api/client';
import { isNotRunMessage, pickWorkspace } from '../../api/workspace';

export type ResourceState<T> =
  | { state: 'loading' }
  | { state: 'error'; message: string }
  | { state: 'not-run' }
  | { state: 'empty' }
  | { state: 'ready'; data: T };

export function useProjectResource<T>(
  fetcher: (projectId: string) => Promise<T>,
): [ResourceState<T>, () => void] {
  const [resource, setResource] = useState<ResourceState<T>>({ state: 'loading' });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    setResource({ state: 'loading' });
    listProjects()
      .then(async (projects) => {
        const project = pickWorkspace(projects.items);
        if (!project) return { state: 'empty' as const };
        const data = await fetcher(project.id);
        return { state: 'ready' as const, data };
      })
      .then((next) => {
        if (active) setResource(next);
      })
      .catch((err: unknown) => {
        if (!active) return;
        const message = err instanceof Error ? err.message : 'Request failed';
        setResource(isNotRunMessage(message) ? { state: 'not-run' } : { state: 'error', message });
      });
    return () => {
      active = false;
    };
  }, [fetcher, attempt]);

  return [resource, () => setAttempt((n) => n + 1)];
}

export function plural(count: number, one: string, many: string): string {
  return count === 1 ? one : many;
}
