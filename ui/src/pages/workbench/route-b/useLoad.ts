import { useCallback, useEffect, useRef, useState } from 'react';

export interface LoadState<T> {
  /** undefined until the first load settles; null when the API has no project. */
  data: T | null | undefined;
  loading: boolean;
  error: string | null;
  /** True when the last refresh failed but earlier data is still shown. */
  stale: boolean;
  reload: () => void;
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'The API did not respond.';
}

export function useLoad<T>(load: () => Promise<T | null>, key: string): LoadState<T> {
  const [data, setData] = useState<T | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const loader = useRef(load);
  loader.current = load;

  useEffect(() => {
    let active = true;
    setLoading(true);
    loader.current()
      .then((next) => {
        if (!active) return;
        setData(next);
        setError(null);
        setLoading(false);
      })
      .catch((caught: unknown) => {
        if (!active) return;
        setError(errorMessage(caught));
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [key, tick]);

  const reload = useCallback(() => setTick((value) => value + 1), []);
  return {
    data,
    loading,
    error,
    stale: error !== null && data !== undefined,
    reload,
  };
}
