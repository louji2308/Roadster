import type { Loadable } from './serverState';
import type { ApiMeta, Project } from '../../../api/types';
import { pickWorkspace } from '../../../api/workspace';
import type { TemplateSpec, TextOverrides } from './types';

export const MACHINE_LINE = 'MACHINE-GENERATED — FOR OFFICER REVIEW';

export type ModeLabel = 'SYNTHETIC' | 'REAL' | 'LOADING' | 'UNAVAILABLE';

const PILL: Record<ModeLabel, string> = {
  SYNTHETIC: 'SYNTHETIC DEMONSTRATION',
  REAL: 'REAL DATA',
  LOADING: 'LOADING MODE',
  UNAVAILABLE: 'MODE UNAVAILABLE',
};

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

/** Header row shared by every template screen, matched by the template's own copy. */
export function chromeOverrides(spec: TemplateSpec, mode: ModeLabel, _projectLabel: string): TextOverrides {
  const out: TextOverrides = {};
  for (const item of spec.texts) {
    switch (item.text) {
      case 'MACHINE-GENERATED   /   FOR OFFICER REVIEW':
        out[item.id] = MACHINE_LINE;
        break;
      case 'SYNTHETIC DEMONSTRATION':
        out[item.id] = mode === 'SYNTHETIC' ? null : PILL[mode];
        break;
      case 'Dashboard':
      case 'How it works':
      case 'DEMO-A  ▾':
      case 'Synthetic':
      case 'Presenter':
        out[item.id] = null;
        break;
      default:
        break;
    }
  }
  return out;
}

/** Mode the watermark follows: only a known SYNTHETIC mode is watermarked. */
export function watermarkMode(meta: Loadable<ApiMeta>): 'SYNTHETIC' | undefined {
  return meta.status === 'ready' && meta.value.mode === 'SYNTHETIC' ? 'SYNTHETIC' : undefined;
}

export function projectText(items: Loadable<Project[]>): string {
  if (items.status === 'loading') return 'Loading';
  if (items.status === 'error') return 'Unavailable';
  return pickWorkspace(items.value)?.code ?? 'No project yet';
}
