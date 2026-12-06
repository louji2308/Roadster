import { Card, StampBand, StatePanel, Watermark } from '../../components/kit';
import { UI_FIXTURES } from '../../fixtures';
import type { DataMode } from '../../design/tokens';
import type { CoverageRecord } from '../coverage/CoveragePage';

export interface AccuracyMetric {
  label: string;
  value: number;
  low: number;
  high: number;
  n: number;
}

export interface AccuracyMiss {
  id: string;
  rule_id: string;
  reason: string;
}

export interface AccuracyCard {
  metrics: AccuracyMetric[];
  misses: AccuracyMiss[];
}

export interface ScoreboardPayload {
  mode: DataMode;
  run_id: string | null;
  accuracy: AccuracyCard | null;
  coverage: CoverageRecord[];
}

export function scoreboardFixtures(): ScoreboardPayload[] {
  return UI_FIXTURES.filter((f) => f.kind === 'scoreboard').map(
    (f) => f.payload as unknown as ScoreboardPayload,
  );
}

function pct(value: number): number {
  return Math.min(100, Math.max(0, value * 100));
}

export function IntervalBar({ metric }: { metric: AccuracyMetric }) {
  const low = pct(metric.low);
  const high = pct(metric.high);
  const value = pct(metric.value);
  return (
    <figure className="interval-row" data-metric={metric.label}>
      <figcaption>
        {metric.label} <span className="tnum">n={metric.n}</span>
      </figcaption>
      <svg viewBox="0 0 100 12" preserveAspectRatio="none" width="100%" height="24" role="img"
        aria-label={`${metric.label} ${value.toFixed(1)} percent, interval ${low.toFixed(1)} to ${high.toFixed(1)}`}>
        <rect x="0" y="4" width="100" height="4" fill="#cccccc" stroke="#000" strokeWidth="0.4" />
        <rect x={low} y="2" width={Math.max(0, high - low)} height="8" fill="#dceeff" stroke="#000" strokeWidth="0.4" />
        <line x1={value} y1="0" x2={value} y2="12" stroke="#000" strokeWidth="1" />
      </svg>
      <p className="tnum">
        {value.toFixed(1)}% (interval {low.toFixed(1)}–{high.toFixed(1)}%)
      </p>
    </figure>
  );
}

export function AccuracyPage() {
  const runs = scoreboardFixtures();
  return (
    <main className="accuracy-page">
      <StampBand />
      <h1 className="display-title">Accuracy card</h1>
      <p>Figures come only from a recorded run. Misses are listed beside the numbers.</p>
      {runs.map((run) => (
        <Card
          key={run.run_id ?? 'unrun'}
          eyebrow={run.run_id ?? 'no run recorded'}
          title={run.accuracy ? 'Scored run' : 'Not scored'}
          tone="lavender"
          footnote="MACHINE-GENERATED — FOR OFFICER REVIEW"
        >
          <Watermark mode={run.mode} />
          {run.accuracy === null ? (
            <StatePanel
              kind="empty"
              title="No accuracy figures"
              text="This run has no scored accuracy. No number is shown until a recorded run produces one."
            />
          ) : (
            <>
              {run.accuracy.metrics.map((metric) => (
                <IntervalBar key={metric.label} metric={metric} />
              ))}
              <h4>Misses</h4>
              {run.accuracy.misses.length === 0 ? (
                <p>No misses recorded.</p>
              ) : (
                <ul className="miss-list">
                  {run.accuracy.misses.map((miss) => (
                    <li key={miss.id} data-miss={miss.id}>
                      <span className="tnum">{miss.rule_id}</span> — {miss.reason}
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </Card>
      ))}
    </main>
  );
}
