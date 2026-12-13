import type { ReactNode } from 'react';

/** The template's card background. Covers sample artwork that cannot be drawn from live values. */
const CARD_FILL = '#ffffff';
const FUNNEL_TRACK_X = 271;
const FUNNEL_BAR_MAX = 344;

export interface FunnelValues {
  candidates: number | null;
  survived: number | null;
  raised: number | null;
  confirmed: number | null;
}

/**
 * Draws the "How observations survived" bars from the API values. Bars share one scale:
 * the largest value fills the track. A missing value (null) or zero draws no bar.
 *
 * Stages, in order: candidates = engine candidates in the recorded run; survived = findings
 * the Skeptic did not downgrade (verdict CONFLICT or INCONCLUSIVE); raised = findings on the
 * workbench; confirmed = findings with review status CONFIRMED.
 */
export function funnelOverlay(values: FunnelValues): ReactNode {
  const rows = [
    { stage: 'candidates', y: 737, color: '#dceeff', value: values.candidates },
    { stage: 'survived', y: 773, color: '#e9dcff', value: values.survived },
    { stage: 'raised', y: 809, color: '#ffe078', value: values.raised },
    { stage: 'confirmed', y: 845, color: '#202722', value: values.confirmed },
  ];
  const max = Math.max(0, ...rows.map((row) => row.value ?? 0));
  return (
    <>
      <div style={{ position: 'absolute', left: 266, top: 728, width: 370, height: 132, background: CARD_FILL }} />
      {rows.map((row) => {
        if (row.value === null || row.value <= 0 || max === 0) return null;
        return (
          <div
            key={row.y}
            data-stage={row.stage}
            aria-hidden="true"
            style={{
              position: 'absolute',
              left: FUNNEL_TRACK_X,
              top: row.y,
              width: Math.round((FUNNEL_BAR_MAX * row.value) / max),
              height: 13,
              background: row.color,
            }}
          />
        );
      })}
    </>
  );
}

/** The page-readability card's text, set where the template's placeholder bar was. */
export function readabilityOverlay(text: string): ReactNode {
  return (
    <div
      data-testid="page-readability"
      style={{
        position: 'absolute',
        left: 90,
        top: 904,
        width: 740,
        fontFamily: "'Hanken Grotesk', Arial, sans-serif",
        fontSize: 16,
        lineHeight: '24px',
      }}
    >
      {text}
    </div>
  );
}
