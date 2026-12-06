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

const MAX_CHIPS = 12;

/**
 * Replaces the sample page-readability grid with one chip per unread page from the API.
 * The grid's 52 template cells are sample artwork and are covered, not repainted.
 */
export function unreadPagesOverlay(pages: number[]): ReactNode {
  const shown = pages.slice(0, MAX_CHIPS);
  const more = pages.length - shown.length;
  return (
    <>
      <div style={{ position: 'absolute', left: 84, top: 896, width: 762, height: 68, background: CARD_FILL }} />
      {shown.map((page, index) => (
        <span
          key={page}
          style={{
            position: 'absolute',
            left: 90 + index * 58,
            top: 912,
            width: 52,
            height: 24,
            borderRadius: 12,
            border: '1px solid #ae351d',
            background: '#ffe1d5',
            color: '#ae351d',
            fontFamily: "'IBM Plex Mono', monospace",
            fontSize: 13,
            fontWeight: 500,
            lineHeight: '22px',
            textAlign: 'center',
          }}
        >
          p. {page}
        </span>
      ))}
      {more > 0 && (
        <span style={{ position: 'absolute', left: 90 + shown.length * 58, top: 916, fontSize: 14, color: '#50605a' }}>
          +{more} more
        </span>
      )}
    </>
  );
}
