import { useEffect, useState } from 'react';
import { Card, StampBand, StatePanel, Watermark } from '../../components/kit';
import { getScoreboard } from '../../api/client';
import type { ScoreboardResponse } from '../../api/types';

type Rate = { value: number; denominator: number; wilson95: [number, number] | null } | null;
type Detail = {
  run_id: string | null;
  overall: { precision: Rate; recall: Rate } | null;
  families: { family: string; detected: number | null; expected: number; recall: Rate }[];
  misses: { id: string; family: string; reason: string }[];
};
type State = { kind: 'loading' } | { kind: 'error'; message: string } | { kind: 'loaded'; run: ScoreboardResponse; detail: Detail | null };

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000';

function RateDisplay({ label, rate }: { label: string; rate: Rate }) {
  if (!rate) return <p>{label}: unavailable</p>;
  const pct = (value: number) => `${(value * 100).toFixed(1)}%`;
  return <p className="tnum">{label}: {pct(rate.value)} (n={rate.denominator}){rate.wilson95 && ` — Wilson 95% ${pct(rate.wilson95[0])}–${pct(rate.wilson95[1])}`}</p>;
}

export function AccuracyPage() {
  const [state, setState] = useState<State>({ kind: 'loading' });
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const run = await getScoreboard();
        let detail: Detail | null = null;
        if (run.accuracy !== null) {
          if (!run.run_id) throw new Error('Inconsistent assurance run_id');
          const response = await fetch(`${API_BASE}/api/assurance/detail?run_id=${encodeURIComponent(run.run_id)}`);
          if (!response.ok) {
            const body = await response.json().catch(() => null) as { detail?: string; message?: string } | null;
            throw new Error(body?.message ?? body?.detail ?? `Request failed with ${response.status}`);
          }
          detail = await response.json() as Detail;
          if (detail.run_id !== run.run_id) throw new Error('Inconsistent assurance run_id');
        }
        if (active) setState({ kind: 'loaded', run, detail });
      } catch (error) {
        if (active) setState({ kind: 'error', message: error instanceof Error ? error.message : 'Network error' });
      }
    }
    void load();
    return () => { active = false; };
  }, []);
  return (
    <main className="accuracy-page">
      <StampBand />
      <h1 className="display-title">Accuracy card</h1>
      <p>Figures come only from a recorded run. Misses are listed beside the numbers.</p>
      {state.kind === 'loading' && <p>Loading accuracy…</p>}
      {state.kind === 'error' && <StatePanel kind="error" title="Error loading accuracy" text={state.message} />}
      {state.kind === 'loaded' && <Card eyebrow={state.run.run_id ?? 'no run recorded'} title={state.run.accuracy ? 'Scored run' : 'Not scored'} tone="lavender" footnote="MACHINE-GENERATED — FOR OFFICER REVIEW">
        <Watermark mode={state.run.mode} />
        {state.run.accuracy === null ? <StatePanel kind="empty" title="No accuracy figures" text="No recorded scored run." /> : <>
          <p className="tnum">Sample size: {state.run.accuracy.sample_size}; false positives: {state.run.accuracy.false_positives}; false negatives: {state.run.accuracy.false_negatives}</p>
          <RateDisplay label="Precision" rate={state.detail?.overall?.precision ?? null} />
          <RateDisplay label="Recall" rate={state.detail?.overall?.recall ?? null} />
          <h4>Per-family results</h4>
          {state.detail?.families.map((family) => <div key={family.family}><p>{family.family}: {family.detected ?? '—'} / {family.expected}</p><RateDisplay label="Recall" rate={family.recall} /></div>)}
          <h4>Misses</h4>
          {state.detail?.misses.length ? <ul className="miss-list">{state.detail.misses.map((miss) => <li key={miss.id}>{miss.family} — {miss.reason}</li>)}</ul> : <p>No misses recorded.</p>}
        </>}
      </Card>}
    </main>
  );
}
