import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import type { ApiMeta } from '../../api/types';
import { StatePanel } from '../../components/kit';
import { MACHINE_LINE, MODE_SHORT, type ModeLabel } from '../landing/template/chrome';
import { TemplateScreen } from '../landing/template/TemplateScreen';
import type { Loadable } from '../landing/template/serverState';
import type { TemplateSpec, TextOverrides } from '../landing/template/types';
import './extra.css';

export interface HeaderInfo {
  mode: ModeLabel;
  projectLabel: string;
  watermark: 'SYNTHETIC' | undefined;
}

const PILL: Record<ModeLabel, string> = {
  SYNTHETIC: 'SYNTHETIC DEMONSTRATION',
  REAL: 'REAL DATA',
  LOADING: 'LOADING MODE',
  UNAVAILABLE: 'MODE UNAVAILABLE',
};

export function headerFor<T extends { meta: ApiMeta }>(
  state: Loadable<T>,
  projectCode: (value: T) => string | null,
): HeaderInfo {
  if (state.status === 'loading') return { mode: 'LOADING', projectLabel: 'Loading', watermark: undefined };
  if (state.status === 'error') return { mode: 'UNAVAILABLE', projectLabel: 'Unavailable', watermark: undefined };
  const { meta } = state.value;
  return {
    mode: meta.mode,
    projectLabel: projectCode(state.value) ?? 'No project yet',
    watermark: meta.mode === 'SYNTHETIC' ? 'SYNTHETIC' : undefined,
  };
}

/** Header row shared by the extra screens; copy is matched against the template's own text. */
function headerOverrides(spec: TemplateSpec, header: HeaderInfo): TextOverrides {
  const out: TextOverrides = {};
  for (const item of spec.texts) {
    const text = item.text;
    if (text === 'MACHINE-GENERATED   /   FOR OFFICER REVIEW') out[item.id] = MACHINE_LINE;
    else if (text === 'Dashboard') out[item.id] = <Link to="/dashboard">Dashboard</Link>;
    else if (text === 'How it works') out[item.id] = <a href="/#how-a-dpr-is-read">How it works</a>;
    else if (text === 'Presenter') out[item.id] = <Link to="/presenter">Presenter</Link>;
    else if (/^DEMO-[A-Z]\s+▾$/.test(text)) {
      out[item.id] = <span style={header.projectLabel.length > 8 ? { fontSize: 14 } : undefined}>{header.projectLabel}</span>;
    }
    else if (text === 'SYNTHETIC DEMONSTRATION') out[item.id] = header.mode === 'SYNTHETIC' ? null : PILL[header.mode];
    else if (text === 'Synthetic') out[item.id] = MODE_SHORT[header.mode];
  }
  return out;
}

/** Links for template spans, keyed by span id: [id, label as drawn, destination]. */
export function linkOverrides(entries: Array<[string, string, string]>): TextOverrides {
  const out: TextOverrides = {};
  for (const [id, label, to] of entries) out[id] = <Link to={to}>{label}</Link>;
  return out;
}

/** A span that stays visible as a control but cannot be used in this build. */
export function unavailable(label: string, reason: string): ReactNode {
  return (
    <span aria-disabled="true" title={reason}>
      {label}
    </span>
  );
}

/** Value text for a span: loading and failed reads never look like a real zero. */
export function valueText<T>(state: Loadable<T>, ready: (value: T) => string, pending = '…', failed = '—'): string {
  if (state.status === 'loading') return pending;
  if (state.status === 'error') return failed;
  return ready(state.value);
}

export function StateBanner({ state }: { state: Loadable<unknown> }) {
  if (state.status === 'ready') return null;
  return (
    <div className="page band--white">
      {state.status === 'loading' ? (
        <StatePanel kind="loading" title="Loading workspace data" text="Reading the local API." />
      ) : (
        <StatePanel kind="error" title="Workspace data did not load" text={state.message} />
      )}
    </div>
  );
}

export interface ExtraScreenProps {
  id: string;
  label: string;
  spec: TemplateSpec;
  header: HeaderInfo;
  text: TextOverrides;
  banner?: ReactNode;
  children?: ReactNode;
}

export function ExtraScreen({ id, label, spec, header, text, banner, children }: ExtraScreenProps) {
  return (
    <div className="tpl-stage">
      {banner}
      <TemplateScreen
        id={id}
        label={label}
        spec={spec}
        text={{ ...headerOverrides(spec, header), ...text }}
        mode={header.watermark}
      >
        {children}
      </TemplateScreen>
    </div>
  );
}

/** A preview picture in a template slot; the owner-supplied image is cropped to fill the slot. */
export function PreviewImage({ src, alt, left, top, width, height }: { src: string; alt: string; left: number; top: number; width: number; height: number }) {
  return <img className="extra-preview" src={src} alt={alt} style={{ left, top, width, height, objectFit: 'cover' }} />;
}
