import type { Loadable } from './serverState';
import type { ApiMeta } from '../../../api/types';

export type ModeLabel = 'SYNTHETIC' | 'REAL' | 'LOADING' | 'UNAVAILABLE';

export const MODE_SHORT: Record<ModeLabel, string> = {
  SYNTHETIC: 'Synthetic',
  REAL: 'Real',
  LOADING: 'Loading',
  UNAVAILABLE: 'Unavailable',
};

export function modeLabel(meta: Loadable<ApiMeta>): ModeLabel {
  if (meta.status === 'loading') return 'LOADING';
  if (meta.status === 'error') return 'UNAVAILABLE';
  return meta.value.mode;
}

/** Mode the watermark follows: only a known SYNTHETIC mode is watermarked. */
export function watermarkMode(meta: Loadable<ApiMeta>): 'SYNTHETIC' | undefined {
  return meta.status === 'ready' && meta.value.mode === 'SYNTHETIC' ? 'SYNTHETIC' : undefined;
}
