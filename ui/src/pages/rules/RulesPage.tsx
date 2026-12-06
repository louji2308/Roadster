import { useEffect, useState, type ReactNode } from 'react';
import { listRules, restoreRule } from '../../api/client';
import type { RuleCard, RuleListResponse } from '../../api/types';
import './rules.css';

// Positions are the template's Y coordinates minus 95px; the app shell draws the band and nav above.
const BASE_ROWS = 4;
const ROW_PITCH = 52;
const CARD_HEIGHT = 344;
const STATUS_TEXT: Record<RuleCard['status'], string> = {
  ACTIVE: 'Active',
  ADVISORY_ONLY: 'Demoted',
  DISABLED: 'Disabled',
};

type LoadState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'loaded'; data: RuleListResponse };

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'Network error';
}

function Abs({ x, y, w, className, title, children }: {
  x: number;
  y: number;
  w?: number;
  className: string;
  title?: string;
  children: ReactNode;
}) {
  return (
    <div className={`rg-abs ${className}`} style={{ left: x, top: y, width: w }} title={title}>
      {children}
    </div>
  );
}

export function RulesPage() {
  const [state, setState] = useState<LoadState>({ kind: 'loading' });
  const [busy, setBusy] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  async function load() {
    try {
      setState({ kind: 'loaded', data: await listRules() });
    } catch (error) {
      setState({ kind: 'error', message: errorText(error) });
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function restore(id: string) {
    setBusy(id);
    setActionError(null);
    try {
      await restoreRule(id);
      await load();
    } catch (error) {
      setActionError(errorText(error));
    } finally {
      setBusy(null);
    }
  }

  const items = state.kind === 'loaded' ? state.data.items : [];
  const mode = state.kind === 'loaded' ? state.data.mode : null;
  const demoted = items.filter((rule) => rule.status === 'ADVISORY_ONLY');
  const extra = Math.max(0, items.length - BASE_ROWS) * ROW_PITCH;
  const footerY = 916 + extra;
  const panelHeight = Math.max(279, 170 + 84 * demoted.length);

  return (
    <div className="rg-screen" data-testid="rules-screen" style={{ height: footerY + 60 }}>
      <Abs x={64} y={61} className="rg-eyebrow rg-pre">RULES   /   GOVERNANCE</Abs>
      <Abs x={62} y={86} className="rg-display">Rule registry</Abs>
      <Abs x={65} y={162} className="rg-intro">
        Inspect each rule’s source, severity cap and officer feedback before using its result.
      </Abs>
      {mode === 'SYNTHETIC' && <div className="rg-synthetic" style={{ left: 1276, top: 24 }}>SYNTHETIC</div>}

      {actionError && (
        <div role="alert" className="rg-alert" style={{ left: 64, top: 200 }}>
          Restore failed. {actionError}
        </div>
      )}

      <div className="rg-card" style={{ left: 64, top: 226, width: 1312, height: CARD_HEIGHT + extra }} />
      <Abs x={90} y={251} className="rg-section">Registered checks</Abs>
      <div className="rg-band" style={{ left: 86, top: 303, width: 1268, height: 38 }} />
      <Abs x={98} y={313} className="rg-th">RULE</Abs>
      <Abs x={398} y={313} className="rg-th">PARAMETER</Abs>
      <Abs x={582} y={313} className="rg-th">PROVENANCE</Abs>
      <Abs x={997} y={313} className="rg-th">STATUS</Abs>

      {items.map((rule, index) => {
        const top = 341 + ROW_PITCH * index;
        const label = `${rule.id} · ${rule.title}`;
        return (
          <div key={rule.id} data-rule={rule.id} data-status={rule.status}>
            <Abs x={98} y={top + 16} w={280} className="rg-cell rg-clip" title={label}>
              <span className="rg-code">{rule.id}</span> · {rule.title}
            </Abs>
            <Abs x={398} y={top + 16} w={170} className="rg-cell rg-clip" title={rule.parameter}>{rule.parameter}</Abs>
            <Abs x={582} y={top + 16} w={80} className="rg-cell">{rule.provenance}</Abs>
            <Abs x={997} y={top + 16} w={110} className="rg-mono">{STATUS_TEXT[rule.status]}</Abs>
            <div className="rg-rule-line" style={{ left: 86, top: 393 + ROW_PITCH * index, width: 1268 }} />
          </div>
        );
      })}

      {state.kind === 'loading' && <Abs x={98} y={357} className="rg-body">Loading rules…</Abs>}
      {state.kind === 'error' && (
        <Abs x={98} y={357} className="rg-alert" w={1100}>
          <span role="alert">Rules could not be loaded. {state.message}</span>
        </Abs>
      )}
      {state.kind === 'loaded' && items.length === 0 && (
        <Abs x={98} y={357} className="rg-body">No rules are registered.</Abs>
      )}

      {demoted.length > 0 && (
        <>
          <div className="rg-panel" style={{ left: 759, top: 592, width: 617, height: panelHeight }} />
          <Abs x={782} y={614} className="rg-eyebrow rg-pre">
            {demoted.length === 1 ? `CIRCUIT BREAKER   /   ${demoted[0].id}` : 'CIRCUIT BREAKER'}
          </Abs>
          <Abs x={782} y={651} className="rg-section">
            {demoted.length === 1 ? 'Rule demoted to Advisory' : 'Rules demoted to Advisory'}
          </Abs>
          <div className="rg-panel-text" style={{ left: 782, top: 703, width: 560 }}>
            The circuit breaker recorded its demotion. An officer can restore it.
          </div>
          {demoted.map((rule, index) => {
            const top = 757 + 84 * index;
            return (
              <div key={rule.id}>
                <Abs x={782} y={top} w={560} className="rg-cell rg-clip" title={rule.title}>
                  <span className="rg-code">{rule.id}</span> · {rule.title}
                </Abs>
                <button
                  type="button"
                  className="rg-restore"
                  style={{ left: 782, top: top + 40 }}
                  disabled={busy !== null}
                  onClick={() => void restore(rule.id)}
                >
                  {busy === rule.id ? 'Restoring…' : 'Restore rule'}
                </button>
              </div>
            );
          })}
        </>
      )}

      <div className="rg-rule-line" style={{ left: 64, top: footerY, width: 1312 }} />
      <Abs x={64} y={footerY + 23} className="rg-footnote">
        Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement.
      </Abs>
      <Abs x={933} y={footerY + 37} className="rg-sign">Drawn by Roadster   ·   Checked by officer  __________</Abs>
    </div>
  );
}
