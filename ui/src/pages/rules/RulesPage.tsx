import { useEffect, useState, type ReactNode } from 'react';
import { listRules, restoreRule } from '../../api/client';
import type { RuleCard, RuleListResponse } from '../../api/types';
import './rules.css';

// Positions are the template's Y coordinates minus 95px; the app shell draws the band and nav above.
const FIRST_ROW = 341;
const ROW_PITCH = 68;
const HEADER_TO_ROWS = 115;
const CARD_PADDING = 16;
const SCREEN_BOTTOM = 40;
const STATUS_TEXT: Record<RuleCard['status'], string> = {
  ACTIVE: 'Active',
  ADVISORY_ONLY: 'Advisory only',
  DISABLED: 'Disabled',
};

type LoadState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'loaded'; data: RuleListResponse };

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'Network error';
}

function provenanceText(rule: RuleCard): string {
  return rule.provenance === 'C' ? 'C · advisory only' : rule.provenance;
}

function sourceText(rule: RuleCard): string {
  return rule.provision_ids.length > 0 ? rule.provision_ids.join(', ') : 'not recorded';
}

// Provenance C is advisory only (D-07), so it is never restored to Active.
function canRestore(rule: RuleCard): boolean {
  return rule.status !== 'ACTIVE' && rule.provenance !== 'C';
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
  const rows = Math.max(1, items.length);
  const cardHeight = HEADER_TO_ROWS + rows * ROW_PITCH + CARD_PADDING;
  const screenHeight = FIRST_ROW - HEADER_TO_ROWS + cardHeight + SCREEN_BOTTOM;

  return (
    <div className="rg-screen" data-testid="rules-screen" style={{ height: screenHeight }}>
      <Abs x={64} y={61} className="rg-eyebrow rg-pre">RULES   /   GOVERNANCE</Abs>
      <Abs x={62} y={86} className="rg-display">Rule registry</Abs>
      <Abs x={65} y={162} className="rg-intro">
        Rules with provenance C are advisory only. CRITICAL and MAJOR findings need provenance A or B.
      </Abs>
      {mode === 'SYNTHETIC' && <div className="rg-synthetic" style={{ left: 1276, top: 24 }}>SYNTHETIC</div>}

      {actionError && (
        <div role="alert" className="rg-alert" style={{ left: 64, top: 200 }}>
          Restore failed. {actionError}
        </div>
      )}

      <div className="rg-card" style={{ left: 64, top: FIRST_ROW - HEADER_TO_ROWS, width: 1312, height: cardHeight }} />
      <Abs x={90} y={251} className="rg-section">Registered checks</Abs>
      <div className="rg-band" style={{ left: 86, top: 303, width: 1268, height: 38 }} />
      <Abs x={98} y={313} className="rg-th">RULE</Abs>
      <Abs x={398} y={313} className="rg-th">PARAMETER</Abs>
      <Abs x={582} y={313} className="rg-th">PROVENANCE</Abs>
      <Abs x={997} y={313} className="rg-th">STATUS</Abs>

      {items.map((rule, index) => {
        const top = FIRST_ROW + ROW_PITCH * index;
        const label = `${rule.id} · ${rule.title}`;
        return (
          <div key={rule.id} data-rule={rule.id} data-status={rule.status}>
            <Abs x={98} y={top + 12} w={280} className="rg-cell rg-clip" title={label}>
              <span className="rg-code">{rule.id}</span> · {rule.title}
            </Abs>
            <Abs x={98} y={top + 36} w={280} className="rg-code rg-clip" title={sourceText(rule)}>
              {`Source: ${sourceText(rule)}`}
            </Abs>
            <Abs x={398} y={top + 12} w={170} className="rg-cell rg-clip" title={rule.parameter}>{rule.parameter}</Abs>
            <Abs x={582} y={top + 12} w={380} className="rg-cell">{provenanceText(rule)}</Abs>
            <Abs x={997} y={top + 12} w={150} className="rg-mono">{STATUS_TEXT[rule.status]}</Abs>
            {canRestore(rule) && (
              <button
                type="button"
                className="rg-restore"
                style={{ left: 1160, top: top + 8, width: 120, height: 34 }}
                disabled={busy !== null}
                onClick={() => void restore(rule.id)}
              >
                {busy === rule.id ? 'Restoring…' : 'Restore rule'}
              </button>
            )}
            <div className="rg-rule-line" style={{ left: 86, top: top + ROW_PITCH, width: 1268 }} />
          </div>
        );
      })}

      {state.kind === 'loading' && <Abs x={98} y={FIRST_ROW + 16} className="rg-body">Loading rules…</Abs>}
      {state.kind === 'error' && (
        <Abs x={98} y={FIRST_ROW + 16} className="rg-alert" w={1100}>
          <span role="alert">Rules could not be loaded. {state.message}</span>
        </Abs>
      )}
      {state.kind === 'loaded' && items.length === 0 && (
        <Abs x={98} y={FIRST_ROW + 16} className="rg-body">No rules are registered.</Abs>
      )}

    </div>
  );
}
