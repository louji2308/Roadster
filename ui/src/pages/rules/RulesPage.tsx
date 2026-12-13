import { useEffect, useState, type ReactNode } from 'react';
import { getCoverage, listProjects, listRules, restoreRule } from '../../api/client';
import type { CoverageRecord, RuleCard, RuleListResponse } from '../../api/types';
import { isNotRunMessage, pickWorkspace } from '../../api/workspace';
import './rules.css';

const STATUS_TEXT: Record<RuleCard['status'], string> = {
  ACTIVE: 'Active',
  ADVISORY_ONLY: 'Advisory only',
  DISABLED: 'Disabled',
};

type LoadState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'loaded'; data: RuleListResponse };

/** The engine checks come from a run's coverage record; without a run there is none to list. */
type ChecksState =
  | { kind: 'loading' }
  | { kind: 'none'; reason: string }
  | { kind: 'loaded'; records: CoverageRecord[] };

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'Network error';
}

function provenanceText(rule: RuleCard): string {
  return rule.provenance === 'C' ? 'C · advisory only' : rule.provenance;
}

function sourceText(rule: RuleCard): string {
  return rule.provision_ids.length > 0 ? rule.provision_ids.join(', ') : 'not recorded';
}

/**
 * A restore clears a circuit-breaker demotion, so it is offered only for a rule the breaker demoted
 * (the API reports a demotion reason then). A status the registry sets is not changed by a restore.
 */
function canRestore(rule: RuleCard): boolean {
  return Boolean(rule.demotion_reason) && rule.provenance !== 'C';
}

function Abs({ x, y, w, className, title, tag = 'div', children }: {
  x: number;
  y: number;
  w?: number;
  className: string;
  title?: string;
  tag?: 'div' | 'h1';
  children: ReactNode;
}) {
  const Tag = tag;
  return (
    <Tag className={`rg-abs ${className}`} style={{ left: x, top: y, width: w }} title={title}>
      {children}
    </Tag>
  );
}

async function loadChecks(): Promise<ChecksState> {
  try {
    const project = pickWorkspace((await listProjects()).items);
    if (!project) return { kind: 'none', reason: 'No workspace exists yet, so there is no run to list engine checks from.' };
    return { kind: 'loaded', records: (await getCoverage(project.id)).records };
  } catch (error) {
    const message = errorText(error);
    return {
      kind: 'none',
      reason: isNotRunMessage(message)
        ? 'The workspace has no run yet. Engine checks are listed from a run’s coverage record.'
        : `Engine checks could not be read: ${message}`,
    };
  }
}

export function RulesPage() {
  const [state, setState] = useState<LoadState>({ kind: 'loading' });
  const [checks, setChecks] = useState<ChecksState>({ kind: 'loading' });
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
    void loadChecks().then(setChecks);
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
  const cardIds = new Set(items.map((rule) => rule.id));
  const engineChecks = checks.kind === 'loaded' ? checks.records.filter((record) => !cardIds.has(record.rule_id)) : [];

  return (
    <div className="rg-screen" data-testid="rules-screen">
      <Abs x={64} y={61} className="rg-eyebrow rg-pre">RULES   /   GOVERNANCE</Abs>
      <Abs x={62} y={86} className="rg-display" tag="h1">Rule registry</Abs>
      <Abs x={65} y={162} className="rg-intro">
        Rules with provenance C are advisory only. CRITICAL and MAJOR findings need provenance A or B.
      </Abs>

      <div className="rg-flow">
        {actionError && (
          <div role="alert" className="rg-alert">
            Restore did not change anything. {actionError}
          </div>
        )}

        <section className="rg-block" aria-labelledby="rules-cards-title">
          <h2 id="rules-cards-title" className="rg-section">
            Rule cards{state.kind === 'loaded' ? ` (${items.length})` : ''}
          </h2>
          <p className="rg-note">
            Registry rule cards bind a provision to a parameter. A card’s status comes from the registry; a restore only
            clears a demotion made by the circuit breaker.
          </p>
          <div className="rg-table" role="table" aria-label="Rule cards">
            <div className="rg-row rg-row--head" role="row">
              <span role="columnheader" className="rg-th">RULE</span>
              <span role="columnheader" className="rg-th">PARAMETER</span>
              <span role="columnheader" className="rg-th">PROVENANCE</span>
              <span role="columnheader" className="rg-th">STATUS</span>
            </div>
            {items.map((rule) => {
              const label = `${rule.id} · ${rule.title}`;
              return (
                <div key={rule.id} className="rg-row" role="row" data-rule={rule.id} data-status={rule.status}>
                  <span role="cell" className="rg-cell" title={label}>
                    <span className="rg-code">{rule.id}</span> · {rule.title}
                    <span className="rg-code rg-source" title={sourceText(rule)}>{`Source: ${sourceText(rule)}`}</span>
                  </span>
                  <span role="cell" className="rg-cell" title={rule.parameter}>{rule.parameter}</span>
                  <span role="cell" className="rg-cell">{provenanceText(rule)}</span>
                  <span role="cell" className="rg-cell">
                    <span className="rg-mono">{STATUS_TEXT[rule.status]}</span>
                    {rule.demotion_reason && <span className="rg-source" title={rule.demotion_reason}>{rule.demotion_reason}</span>}
                    {canRestore(rule) ? (
                      <button
                        type="button"
                        className="rg-restore"
                        disabled={busy !== null}
                        onClick={() => void restore(rule.id)}
                      >
                        {busy === rule.id ? 'Restoring…' : 'Restore rule'}
                      </button>
                    ) : (
                      <span className="rg-source">
                        {rule.provenance === 'C' ? 'Provenance C is never restored to Active.' : 'Status set by the registry.'}
                      </span>
                    )}
                  </span>
                </div>
              );
            })}
          </div>
          {state.kind === 'loading' && <p className="rg-body">Loading rules…</p>}
          {state.kind === 'error' && <p className="rg-alert" role="alert">Rules could not be loaded. {state.message}</p>}
          {state.kind === 'loaded' && items.length === 0 && <p className="rg-body">No rules are registered.</p>}
        </section>

        <section className="rg-block" aria-labelledby="rules-checks-title">
          <h2 id="rules-checks-title" className="rg-section">
            Engine checks{checks.kind === 'loaded' ? ` (${engineChecks.length})` : ''}
          </h2>
          {checks.kind === 'loading' && <p className="rg-body">Loading the run’s checks…</p>}
          {checks.kind === 'none' && <p className="rg-body" data-testid="rules-checks-none">{checks.reason}</p>}
          {checks.kind === 'loaded' && (
            <>
              <p className="rg-note" data-testid="rules-reconciliation">
                The Coverage record lists {checks.records.length} rule ids: {items.length} rule cards above plus{' '}
                {engineChecks.length} engine checks below.
              </p>
              <div className="rg-table" role="table" aria-label="Engine checks">
                <div className="rg-row rg-row--checks rg-row--head" role="row">
                  <span role="columnheader" className="rg-th">CHECK</span>
                  <span role="columnheader" className="rg-th">ELIGIBLE (ITEMS)</span>
                  <span role="columnheader" className="rg-th">CHECKED (ITEMS)</span>
                  <span role="columnheader" className="rg-th">UNASSESSED (ITEMS)</span>
                </div>
                {engineChecks.map((record) => (
                  <div key={record.rule_id} className="rg-row rg-row--checks" role="row" data-check={record.rule_id}>
                    <span role="cell" className="rg-code" title={record.rule_id}>{record.rule_id}</span>
                    <span role="cell" className="rg-cell">{record.eligible}</span>
                    <span role="cell" className="rg-cell">{record.checked}</span>
                    <span role="cell" className="rg-cell">{record.unassessed}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
