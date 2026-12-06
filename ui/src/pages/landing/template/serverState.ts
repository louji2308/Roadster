import { useEffect, useState } from 'react';
import { getMeta, listProjects } from '../../../api/client';
import type { ApiMeta, Project } from '../../../api/types';

export type Loadable<T> =
  | { status: 'loading' }
  | { status: 'ready'; value: T }
  | { status: 'error'; message: string };

export function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'API unreachable';
}

function useLoadable<T>(load: () => Promise<T>): Loadable<T> {
  const [state, setState] = useState<Loadable<T>>({ status: 'loading' });
  useEffect(() => {
    let active = true;
    load()
      .then((value) => {
        if (active) setState({ status: 'ready', value });
      })
      .catch((error: unknown) => {
        if (active) setState({ status: 'error', message: messageOf(error) });
      });
    return () => {
      active = false;
    };
  }, [load]);
  return state;
}

async function loadProjects(): Promise<Project[]> {
  return (await listProjects()).items;
}

export function useServerMeta(): Loadable<ApiMeta> {
  return useLoadable(getMeta);
}

export function useProjects(): Loadable<Project[]> {
  return useLoadable(loadProjects);
}
