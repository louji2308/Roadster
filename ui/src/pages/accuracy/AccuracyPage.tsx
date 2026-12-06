import { useEffect, useState } from 'react';
import { Card, StampBand, StatePanel, Watermark } from '../../components/kit';
import { getScoreboard } from '../../api/client';
import type { ScoreboardResponse } from '../../api/types';

type Rate = { value: number; denominator: number; wilson95: [number, number] | null } | null;
type Accuracy = {
  sample_size: number;
  precision: number | null;
  recall: number | null;
  false_positives: number;
  false_negatives: number;
};
type ServerState = 'SCORED' | 'UNSCORED' | 'STALE' | 'UNDEFINED' | 'INVALID_ARTIFACT';
type Detail = {
  run_id: string | null;
  accuracy_state: ServerState;
  accuracy: Accuracy | null;
  overall: { precision: Rate; recall: Rate } | null;
  families: { family: string; detected: number | null; expected: number; recall: Rate }[];
  misses: { id: string; family: string; reason: string }[];
};
type State =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'loaded'; run: ScoreboardResponse; detail: Detail };

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000';
const FOOTNOTE = 'MACHINE-GENERATED — FOR OFFICER REVIEW';
const FIGURE_STATES: ServerState[] = ['SCORED', 'UNDEFINED'];

const STATE_COPY: Record<ServerState, { title: string; text: string }> = {
  SCORED: { title: 'Scored run', text: 'Figures come from this recorded run. Misses are listed beside them.' },
  UNSCORED: { title: 'Unscored', text: 'No assurance run is recorded yet. There are no accuracy figures.' },
  STALE: {
    title: 'Stale run',
    text: 'The findings or manifest changed after this run was recorded. Figures are withheld until assurance is run again.',
  },
  UNDEFINED: {
    title: 'Undefined metric',
    text: 'A denominator is zero, so a metric is not defined. The counts are shown instead of a number.',
  },
  INVALID_ARTIFACT: {
    title: 'Invalid artifact',
    text: 'The recorded run file failed its schema or hash checks. Nothing from it is shown.',
  },
};

function pct(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}

function RateDisplay({ label, rate }: { label: string; rate: Rate }) {
  if (!rate) return <p>{label}: not defined (denominator is zero)</p>;
  return (
    <p className="tnum">
      {label}: {pct(rate.value)} (n={rate.denominator})
      {rate.wilson95 && ` · Wilson 95% ${pct(rate.wilson95[0])} to ${pct(rate.wilson95[1])}`}
    </p>
  );
}

function Figures({ accuracy, detail }: { accuracy: Accuracy; detail: Detail }) {
  return (
    <>
      <p className="tnum">
        Sample size: {accuracy.sample_size}; false positives: {accuracy.false_positives}; false negatives: {accuracy.false_negatives}
      </p>
      <RateDisplay label="Precision" rate={detail.overall?.precision ?? null} />
      <RateDisplay label="Recall" rate={detail.overall?.recall ?? null} />
      <h4>Per-family results</h4>
      {detail.families
        .filter((family) => family.detected !== null)
        .map((family) => (
          <div key={family.family}>
            <p className="tnum">{family.family}: {family.detected} / {family.expected}</p>
            <RateDisplay label="Recall" rate={family.recall} />
          </div>
        ))}
      <h4>Misses</h4>
      {detail.misses.length ? (
        <ul className="miss-list">
          {detail.misses.map((miss) => <li key={miss.id}>{miss.family} — {miss.reason}</li>)}
        </ul>
      ) : (
        <p>No misses recorded.</p>
      )}
    </>
  );
}

function Loaded({ run, detail }: { run: ScoreboardResponse; detail: Detail }) {
  const copy = STATE_COPY[detail.accuracy_state];
  const accuracy = FIGURE_STATES.includes(detail.accuracy_state) ? detail.accuracy : null;
  return (
    <Card eyebrow={detail.run_id ?? 'no run recorded'} title={copy.title} tone="lavender" footnote={FOOTNOTE}>
      <Watermark mode={run.mode} />
      <p data-state={detail.accuracy_state}>State: {detail.accuracy_state}. {copy.text}</p>
      {accuracy && <Figures accuracy={accuracy} detail={detail} />}
    </Card>
  );
}

export function AccuracyPage() {
  const [state, setState] = useState<State>({ kind: 'loading' });
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const run = await getScoreboard();
        const query = run.run_id ? `?run_id=${encodeURIComponent(run.run_id)}` : '';
        const response = await fetch(`${API_BASE}/api/assurance/detail${query}`);
        if (!response.ok) {
          const body = await response.json().catch(() => null) as { detail?: string; message?: string } | null;
          throw new Error(body?.message ?? body?.detail ?? `Request failed with ${response.status}`);
        }
        const detail = await response.json() as Detail;
        if (detail.run_id !== run.run_id) throw new Error('Inconsistent assurance run_id');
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
      {state.kind === 'error' && (
        <Card eyebrow="API_ERROR" title="Request failed" tone="lavender" footnote={FOOTNOTE}>
          <StatePanel kind="error" title="Error loading accuracy" text={state.message} />
          <p>This is a failed request, not an unscored run.</p>
        </Card>
      )}
      {state.kind === 'loaded' && <Loaded run={state.run} detail={state.detail} />}
    </main>
  );
}
