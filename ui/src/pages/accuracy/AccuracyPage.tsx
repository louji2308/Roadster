import { useEffect, useState, type ReactNode } from 'react';
import { getScoreboard, listProjects } from '../../api/client';
import { DEMO_PROJECT_ID, isNotRunMessage, pickWorkspace } from '../../api/workspace';
import type { ScoreboardResponse } from '../../api/types';
import { StatePanel } from '../../components/kit';
import './accuracy.css';

// Positions are the template's Y coordinates minus 95px; the app shell draws the band and nav above.
const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000';
const CARD_TOP = 226;
const ROW_A = 43;
const ROW_B = 48;
const ROW_C = 34;
const PLOT_X0 = 284.5;
const PLOT_SCALE = 300;

type AccuracyState = 'SCORED' | 'UNSCORED' | 'STALE' | 'UNDEFINED' | 'INVALID_ARTIFACT';
type Rate = {
  value: number;
  numerator: number;
  denominator: number;
  wilson95: [number, number] | null;
} | null;
type Family = {
  family: string;
  title: string;
  kind: 'defect' | 'hard_negative';
  expected: number;
  detected: number | null;
  recall: Rate;
};
type Miss = { id: string; family: string; title: string; reason: string };
type Detail = {
  mode: 'REAL' | 'SYNTHETIC';
  run_id: string | null;
  manifest_seed: number | null;
  accuracy_state: AccuracyState;
  accuracy: {
    sample_size: number;
    precision: number | null;
    recall: number | null;
    false_positives: number;
    false_negatives: number;
  } | null;
  families: Family[];
  misses: Miss[];
  hard_negatives: { total: number; violations: number; silent: number } | null;
  overall: {
    precision: Rate;
    mapped_raised?: number;
    anchored_raised?: number;
    unmatched_raised?: number;
    duplicate_anchored?: number;
  } | null;
};
type LoadState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'not-run' }
  | { kind: 'loaded'; scoreboard: ScoreboardResponse; detail: Detail };

const STATE_TEXT: Partial<Record<AccuracyState, { title: string; text: string }>> = {
  UNSCORED: { title: 'Unscored', text: 'No assurance run is recorded yet. There are no accuracy figures.' },
  STALE: {
    title: 'Stale run',
    text: 'The findings or manifest changed after this run was recorded. Figures are withheld until assurance is run again.',
  },
  INVALID_ARTIFACT: {
    title: 'Invalid artifact',
    text: 'The recorded run file failed its schema or hash checks. Nothing from it is shown.',
  },
};

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'Network error';
}

async function fetchDetail(projectId?: string): Promise<Detail> {
  const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  const response = await fetch(`${API_BASE}/api/assurance/detail${suffix}`);
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { code?: string; message?: string } | null;
    throw new Error(`${body?.code ?? 'HTTP_ERROR'}: ${body?.message ?? `request failed (${response.status})`}`);
  }
  return (await response.json()) as Detail;
}

function plotX(p: number): number {
  return PLOT_X0 + PLOT_SCALE * p;
}

function pct(value: number): string {
  return `${Math.round(value * 100)}%`;
}

type MissGroup = { family: string; title: string; count: number; reasons: string[] };

function groupMisses(misses: Miss[], families: Family[]): MissGroup[] {
  const titles = new Map<string, string>(families.map((family) => [family.family, family.title]));
  const groups = new Map<string, MissGroup>();
  for (const miss of misses) {
    const group = groups.get(miss.family) ?? {
      family: miss.family,
      title: titles.get(miss.family) ?? miss.title,
      count: 0,
      reasons: [],
    };
    group.count += 1;
    if (!group.reasons.includes(miss.reason)) {
      group.reasons.push(miss.reason);
    }
    groups.set(miss.family, group);
  }
  return [...groups.values()];
}

function Abs({ x, y, w, align, className, title, children }: {
  x: number;
  y: number;
  w?: number;
  align?: 'left' | 'right';
  className: string;
  title?: string;
  children: ReactNode;
}) {
  return (
    <div
      className={`ac-abs ${className}`}
      style={{ left: x, top: y, width: w, textAlign: align }}
      title={title}
    >
      {children}
    </div>
  );
}

export function AccuracyPage() {
  const [state, setState] = useState<LoadState>({ kind: 'loading' });

  useEffect(() => {
    let active = true;
    listProjects()
      .then(async ({ items }) => {
        const workspace = pickWorkspace(items);
        const projectId = workspace && workspace.id !== DEMO_PROJECT_ID ? workspace.id : undefined;
        const [scoreboard, detail] = await Promise.all([
          getScoreboard(projectId),
          fetchDetail(projectId),
        ]);
        return { scoreboard, detail };
      })
      .then((loaded) => {
        if (!active) return;
        setState({ kind: 'loaded', ...loaded });
      })
      .catch((error: unknown) => {
        if (!active) return;
        const message = errorText(error);
        setState(isNotRunMessage(message) ? { kind: 'not-run' } : { kind: 'error', message });
      });
    return () => {
      active = false;
    };
  }, []);

  const detail = state.kind === 'loaded' ? state.detail : null;
  const mode = state.kind === 'loaded' ? state.scoreboard.mode : null;
  const figures = detail !== null && (detail.accuracy_state === 'SCORED' || detail.accuracy_state === 'UNDEFINED');
  const defects = figures && detail ? detail.families.filter((family) => family.kind === 'defect') : [];
  const misses = figures && detail ? detail.misses : [];
  const missGroups = groupMisses(misses, defects);
  const planted = defects.reduce((sum, family) => sum + family.expected, 0);
  const found = defects.reduce((sum, family) => sum + (family.detected ?? 0), 0);

  const cardsHeight = Math.max(358, 179 + ROW_A * defects.length, 166 + ROW_B * defects.length);
  const peachTop = CARD_TOP + cardsHeight + 25;
  const peachHeight = Math.max(253, 151 + ROW_C * missGroups.length);
  const benchTop = peachTop + peachHeight + 23;
  const bottom = figures ? benchTop + 239 : CARD_TOP + 160;
  const footerY = bottom + 48;

  let intro: string | null = null;
  if (figures) {
    const label = mode === 'SYNTHETIC' ? 'Synthetic benchmark fixture' : 'Recorded benchmark run';
    const tail = mode === 'SYNTHETIC' ? ' These figures illustrate the accuracy card.' : '';
    intro = `${label} · ${planted} planted defects across ${defects.length} families.${tail}`;
  } else if (state.kind === 'loading') {
    intro = 'Loading accuracy…';
  } else if (detail) {
    intro = 'No accuracy figures are shown for this run.';
  }

  const stateCopy = detail && !figures ? STATE_TEXT[detail.accuracy_state] : undefined;
  const overall = detail?.overall ?? null;
  const precision = overall?.precision ?? null;
  const mappedRaised = overall?.mapped_raised ?? 0;
  const matchedRaised = overall?.anchored_raised ?? 0;
  const falsePositives = overall?.unmatched_raised ?? 0;
  const repeats = overall?.duplicate_anchored ?? 0;
  const runText = detail?.run_id
    ? `${detail.run_id.toUpperCase()}   /   SEED ${detail.manifest_seed ?? 'not recorded'}`
    : 'NO RECORDED RUN';
  const precisionText = precision
    ? `Precision: ${precision.numerator} of ${precision.denominator} raised findings map to a planted defect (${pct(precision.value)}).`
    : 'Precision is not defined: no raised finding maps to a planted defect.';
  const benchmarkBody = figures ? `${found} of ${planted} planted defects found. ${precisionText}` : '';

  if (state.kind === 'not-run') {
    return (
      <section className="page band--white">
        <StatePanel
          kind="empty"
          title="Not run"
          text="Assurance figures come only from the recorded demonstration run. This workspace has no recorded run."
        />
      </section>
    );
  }

  return (
    <div className="ac-screen" data-testid="accuracy-screen" style={{ height: footerY + 60 }}>
      <Abs x={64} y={61} className="ac-eyebrow ac-pre">ASSURANCE   /   PLANTED-ERROR BENCHMARK</Abs>
      <Abs x={62} y={86} className="ac-display">What the checks caught</Abs>
      {intro && <Abs x={65} y={162} className="ac-intro">{intro}</Abs>}
      {mode === 'SYNTHETIC' && <div className="ac-synthetic" style={{ left: 1276, top: 24 }}>SYNTHETIC</div>}
      {detail && (
        <div className="ac-state" style={{ left: 64, top: 196 }}>
          accuracy_state   {detail.accuracy_state}
        </div>
      )}

      {state.kind === 'error' && (
        <div role="alert">
          <Abs x={64} y={CARD_TOP} className="ac-section">Error loading accuracy</Abs>
          <Abs x={64} y={CARD_TOP + 36} className="ac-alert">{state.message}</Abs>
        </div>
      )}

      {stateCopy && (
        <>
          <div className="ac-card" style={{ left: 64, top: CARD_TOP, width: 1312, height: 160 }} />
          <Abs x={90} y={250} className="ac-section">{stateCopy.title}</Abs>
          <Abs x={90} y={295} className="ac-body">{stateCopy.text}</Abs>
        </>
      )}

      {figures && (
        <>
          <div className="ac-card" style={{ left: 64, top: CARD_TOP, width: 682, height: cardsHeight }} />
          <Abs x={90} y={250} className="ac-section">Recall by defect family</Abs>
          <Abs x={88} y={295} className="ac-body">Dots show recall. Whiskers show 95% Wilson intervals.</Abs>
          <Abs x={90} y={344} className="ac-th">FAMILY</Abs>
          <Abs x={275} y={344} className="ac-th">0%</Abs>
          <Abs x={421} y={344} className="ac-th">50%</Abs>
          <Abs x={566} y={344} className="ac-th">100%</Abs>
          <Abs x={653} y={344} className="ac-th">FOUND</Abs>
          {defects.length === 0 && <Abs x={89} y={383} className="ac-body">No defect families in this run.</Abs>}
          {defects.length > 0 &&
            [0, 0.5, 1].map((p) => (
              <div
                key={p}
                className="ac-grid"
                style={{ left: Math.floor(plotX(p)), top: 377, height: 383 + ROW_A * defects.length - 4 - 377 }}
              />
            ))}
          {defects.map((family, index) => {
            const top = 383 + ROW_A * index;
            const center = top + 11;
            const recall = family.recall;
            const interval = recall?.wilson95 ?? null;
            return (
              <div key={family.family} data-family={family.family}>
                <Abs x={89} y={top} w={190} className="ac-cell ac-clip" title={family.title}>{family.title}</Abs>
                <Abs x={89} y={top + 21} w={190} className="ac-small">
                  {interval
                    ? `95% [${interval[0].toFixed(4)}, ${interval[1].toFixed(4)}]`
                    : 'not defined'}
                </Abs>
                <Abs x={560} y={top - 1} w={133} align="right" className="ac-count">
                  {`${family.detected ?? 0} / ${family.expected}`}
                </Abs>
                {recall && interval && (
                  <>
                    <div className="ac-bar" style={{ left: plotX(interval[0]), top: center - 1, width: plotX(interval[1]) - plotX(interval[0]) }} />
                    <div className="ac-cap" style={{ left: plotX(interval[0]), top: center - 6.5 }} />
                    <div className="ac-cap" style={{ left: plotX(interval[1]), top: center - 6.5 }} />
                    <div className="ac-dot" style={{ left: plotX(recall.value) - 6.5, top: center - 6.5 }} />
                  </>
                )}
              </div>
            );
          })}

          <div className="ac-panel" style={{ left: 770, top: CARD_TOP, width: 606, height: cardsHeight, background: '#dceeff' }} />
          <Abs x={796} y={250} className="ac-section">Planted versus found</Abs>
          <div className="ac-band" style={{ left: 794, top: 305, width: 559, height: 38 }} />
          <Abs x={806} y={315} className="ac-th">FAMILY</Abs>
          <Abs x={999} y={315} className="ac-th">PLANTED</Abs>
          <Abs x={1119} y={315} className="ac-th">FOUND</Abs>
          <Abs x={1237} y={315} className="ac-th">MISSED</Abs>
          {defects.length === 0 && <Abs x={806} y={357} className="ac-body">No defect families in this run.</Abs>}
          {defects.map((family, index) => {
            const top = 357 + ROW_B * index;
            const detected = family.detected ?? 0;
            return (
              <div key={family.family}>
                <Abs x={806} y={top} w={180} className="ac-cell ac-clip" title={family.title}>{family.title}</Abs>
                <Abs x={999} y={top} className="ac-cell">{family.expected}</Abs>
                <Abs x={1119} y={top} className="ac-cell">{detected}</Abs>
                <Abs x={1237} y={top} className="ac-cell">{family.expected - detected}</Abs>
                <div className="ac-rule-line" style={{ left: 794, top: 391 + ROW_B * index, width: 559 }} />
              </div>
            );
          })}
          {defects.length > 0 && overall?.mapped_raised !== undefined && (
            <Abs x={806} y={357 + ROW_B * defects.length + 10} w={547} className="ac-small">
              {`Mapped raised ${mappedRaised} = ${matchedRaised} matched + ${falsePositives} false positives · ${repeats} matches repeat a defect already found`}
            </Abs>
          )}

          <div className="ac-panel" style={{ left: 64, top: peachTop, width: 1312, height: peachHeight, background: '#ffe1d5' }} />
          <Abs x={88} y={peachTop + 21} className="ac-eyebrow ac-alert">
            {`VISIBLE LIMITS   /   ${misses.length} MISSED`}
          </Abs>
          <Abs x={88} y={peachTop + 55} className="ac-section">What we missed</Abs>
          <div className="ac-band" style={{ left: 88, top: peachTop + 101, width: 1264, height: 38 }} />
          <Abs x={100} y={peachTop + 111} className="ac-th">FAMILY</Abs>
          <Abs x={363} y={peachTop + 111} className="ac-th">COUNT</Abs>
          <Abs x={476} y={peachTop + 111} className="ac-th">
            {mode === 'SYNTHETIC' ? 'REASON IN THE FIXTURE' : 'REASON'}
          </Abs>
          {missGroups.length === 0 && (
            <Abs x={100} y={peachTop + 146} className="ac-body">No planted defect was missed in this run.</Abs>
          )}
          {missGroups.map((group, index) => {
            const top = peachTop + 146 + ROW_C * index;
            return (
              <div key={group.family}>
                <Abs x={100} y={top} w={250} className="ac-cell ac-clip" title={group.title}>{group.title}</Abs>
                <Abs x={363} y={top} className="ac-cell">{group.count}</Abs>
                <Abs x={476} y={top} w={840} className="ac-cell ac-clip" title={group.reasons.join('; ')}>
                  {group.reasons.join('; ')}
                </Abs>
                <div className="ac-rule-line" style={{ left: 88, top: peachTop + 173 + ROW_C * index, width: 1264 }} />
              </div>
            );
          })}

          <div className="ac-card" style={{ left: 741, top: benchTop, width: 635, height: 239 }} />
          <Abs x={767} y={benchTop + 24} className="ac-section">Benchmark run card</Abs>
          <Abs x={766} y={benchTop + 74} className="ac-run">{runText}</Abs>
          <div className="ac-panel-text" style={{ left: 766, top: benchTop + 112, width: 540 }}>{benchmarkBody}</div>
          <Abs x={766} y={benchTop + 181} className="ac-body">
            Residual estimate withheld until an independent second review exists.
          </Abs>
          {detail?.hard_negatives && detail.hard_negatives.total > 0 && (
            <Abs x={766} y={benchTop + 206} className="ac-body">
              {`Hard negatives: ${detail.hard_negatives.silent} of ${detail.hard_negatives.total} stayed silent.`}
            </Abs>
          )}
        </>
      )}

      <div className="ac-rule-line" style={{ left: 64, top: footerY, width: 1312 }} />
      <Abs x={64} y={footerY + 23} className="ac-footnote">
        Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement.
      </Abs>
    </div>
  );
}
