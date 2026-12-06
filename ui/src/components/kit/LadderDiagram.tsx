export interface LadderStep {
  key: string;
  label: string;
  detail?: string;
}

export const CLAUSE_1_4_LADDER: LadderStep[] = [
  { key: 'A', label: 'Existing site facts', detail: 'Inventoried condition of the existing asset' },
  { key: 'B', label: 'Proposed works', detail: 'Schedule of proposed construction' },
  { key: 'C', label: 'Facilities', detail: 'Project facilities and amenities' },
  { key: 'D', label: 'Standards / deviations', detail: 'Codes, standards and approved deviations' },
];

export interface LadderDiagramProps {
  steps?: LadderStep[];
  activeKey?: string;
  caption?: string;
}

/**
 * Clause 1.4 precedence ladder visual. It renders an ordering only;
 * precedence itself is always decided by the engine, never by the UI.
 */
export function LadderDiagram({
  steps = CLAUSE_1_4_LADDER,
  activeKey,
  caption = 'Clause 1.4 ladder - precedence is a prediction at DPR stage',
}: LadderDiagramProps) {
  return (
    <figure className="kit-stack">
      <ol className="ladder" aria-label="Clause 1.4 precedence ladder">
        {steps.map((step, index) => (
          <li
            key={step.key}
            className={`ladder__step${step.key === activeKey ? ' ladder__step--active' : ''}`}
            aria-current={step.key === activeKey ? 'step' : undefined}
          >
            <span className="ladder__num tnum">
              {index + 1}
              <span className="muted"> / {step.key}</span>
            </span>
            <strong>{step.label}</strong>
            {step.detail && <span className="muted">{step.detail}</span>}
          </li>
        ))}
      </ol>
      <figcaption className="muted">{caption}</figcaption>
    </figure>
  );
}
