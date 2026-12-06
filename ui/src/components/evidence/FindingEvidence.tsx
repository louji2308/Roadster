import { EvidencePair } from '../kit';
import type { EvidenceReading } from '../kit';
import type { Anchor, Finding } from '../../api/types';

type Value = Finding['values'][number];

function locator(location: Anchor['location']): string {
  return 'page' in location ? `page ${location.page}` : `${location.sheet} ${location.cell}`;
}

function toReading(anchor: Anchor | undefined, value: Value | undefined): EvidenceReading {
  const normalised = value?.normalized_decimal;
  return {
    document: anchor?.doc_id ?? 'no document',
    locator: anchor ? locator(anchor.location) : 'no locator',
    value: value?.literal ?? 'not extracted',
    normalised:
      normalised === undefined || normalised === null
        ? undefined
        : `${normalised}${value?.unit ? ` ${value.unit}` : ''}`,
    basis: anchor
      ? `${anchor.extractor} · rev ${anchor.revision} · read confidence ${anchor.confidence.toFixed(2)}`
      : undefined,
  };
}

export function FindingEvidence({ finding }: { finding: Finding }) {
  const [leftAnchor, rightAnchor] = finding.evidence_pair;
  const [leftValue, rightValue] = finding.values;
  return (
    <EvidencePair
      left={toReading(leftAnchor, leftValue)}
      right={toReading(rightAnchor, rightValue)}
      label={`Evidence pair for ${finding.id}`}
    />
  );
}
