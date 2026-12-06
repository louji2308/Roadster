import type { Finding } from '../../api/types';

export function VerdictNote({ finding }: { finding: Finding }) {
  if (finding.verdict === 'AUTHORITY_CONFLICT') {
    return (
      <section className="verdict-note" data-verdict={finding.verdict} aria-labelledby="verdict-note-title">
        <h3 id="verdict-note-title" className="state-panel__title">Two authorities disagree</h3>
        <p className="state-panel__text">
          The two readings above are each correct under a different edition or provision. The system does not pick
          a winner: the officer must confirm which authority governs this item.
        </p>
        <p className="muted small">Governing source recorded: {finding.governing_source ?? 'none recorded'}</p>
      </section>
    );
  }
  if (finding.verdict === 'INCONCLUSIVE') {
    return (
      <section className="verdict-note" data-verdict={finding.verdict} aria-labelledby="verdict-note-title">
        <h3 id="verdict-note-title" className="state-panel__title">Officer must resolve</h3>
        <p className="state-panel__text">
          The system could not read or order both values with enough certainty to decide. Check the source pages
          above, then confirm or mark this finding not useful with a reason.
        </p>
      </section>
    );
  }
  if (finding.verdict === 'LEGITIMATE_DIFFERENCE') {
    return (
      <section className="verdict-note" data-verdict={finding.verdict} aria-labelledby="verdict-note-title">
        <h3 id="verdict-note-title" className="state-panel__title">Difference explained by the contract</h3>
        <p className="state-panel__text">
          The readings differ, but the provision or basis that applies accounts for the difference. It is shown so
          the officer can confirm the explanation.
        </p>
      </section>
    );
  }
  return null;
}
