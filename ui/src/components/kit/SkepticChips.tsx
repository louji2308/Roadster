import type { RefutationOutcome, RefutationTest } from '../../design/tokens';

export interface Refutation {
  test: RefutationTest;
  outcome: RefutationOutcome;
  note?: string;
}

const OUTCOME_CLASS: Record<RefutationOutcome, string> = {
  CLEARED: 'chip--cleared',
  DOWNGRADED: 'chip--downgraded',
  RECLASSIFIED: 'chip--reclassified',
  NOT_APPLICABLE: 'chip--not-applicable',
};

const OUTCOME_LABEL: Record<RefutationOutcome, string> = {
  CLEARED: 'cleared',
  DOWNGRADED: 'downgraded',
  RECLASSIFIED: 'reclassified',
  NOT_APPLICABLE: 'n/a',
};

export function SkepticChips({ refutations }: { refutations: Refutation[] }) {
  return (
    <ul className="chips" aria-label="Skeptic refutation results">
      {refutations.map((refutation) => (
        <li
          key={refutation.test}
          className={`chip ${OUTCOME_CLASS[refutation.outcome]}`}
          title={refutation.note}
          data-outcome={refutation.outcome}
        >
          <strong>{refutation.test}</strong> {OUTCOME_LABEL[refutation.outcome]}
        </li>
      ))}
    </ul>
  );
}
