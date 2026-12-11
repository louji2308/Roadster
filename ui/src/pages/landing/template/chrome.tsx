import type { Loadable } from './serverState';
import type { ApiMeta } from '../../../api/types';

export type ModeLabel = 'REAL' | 'LOADING' | 'UNAVAILABLE';

export const MODE_SHORT: Record<ModeLabel, string> = {
  REAL: 'Real',
  LOADING: 'Loading',
  UNAVAILABLE: 'Unavailable',
};

export function modeLabel(meta: Loadable<ApiMeta>): ModeLabel {
  if (meta.status === 'loading') return 'LOADING';
  if (meta.status === 'error') return 'UNAVAILABLE';
  return meta.value.mode;
}
