import { basisLabel } from '../../api/labels';
import type { ReactNode } from 'react';

export interface EvidenceReading {
  document: string;
  locator: string;
  value: string;
  normalised?: string;
  basis?: string;
  /** Read-method badge for this side, supplied by the caller. */
  badge?: ReactNode;
}

export interface EvidencePairProps {
  left: EvidenceReading;
  right: EvidenceReading;
  label?: string;
}

function Panel({ reading, side }: { reading: EvidenceReading; side: 'left' | 'right' }) {
  return (
    <div className="evidence__panel" data-side={side}>
      <span className="evidence__anchor">
        {reading.document} - {reading.locator}
      </span>
      {reading.badge}
      <span className="evidence__value tnum">{reading.value}</span>
      {reading.normalised && <span className="evidence__normalised">normalised: {reading.normalised}</span>}
      {reading.basis && <span className="evidence__normalised">basis: {basisLabel(reading.basis)}</span>}
      <span className="muted">extracted from source; numbers copied, not inferred</span>
    </div>
  );
}

/** Two source readings side by side, with the observation between them. */
export function EvidencePair({ left, right, label = 'Evidence pair' }: EvidencePairProps) {
  return (
    <figure className="evidence" role="region" aria-label={label}>
      <Panel reading={left} side="left" />
      <div className="evidence__connector" aria-hidden="true">
        &harr;
      </div>
      <Panel reading={right} side="right" />
    </figure>
  );
}
