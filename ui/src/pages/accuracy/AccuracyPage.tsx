import { Link } from 'react-router-dom';
import { getScoreboard } from '../../api/client';
import type { ScoreboardResponse } from '../../api/types';
import { StatePanel } from '../../components/kit';
import { plural, useProjectResource } from '../coverage/useProjectResource';
import './accuracy.css';

export function AccuracyPage() {
  const [resource, retry] = useProjectResource(getScoreboard);
  return (
    <div className="accuracy-page">
      <span className="accuracy-eyebrow">ASSURANCE   /   OFFICER-VERIFIED</span>
      <h1 className="accuracy-title">Accuracy</h1>
      <p className="accuracy-lede">Precision counts only findings an officer has reviewed. Recall is shown exactly as the server states it.</p>

      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading accuracy" text="Reading the review record from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Accuracy could not load" text={resource.message} actionLabel="Retry" onAction={retry} />
      )}
      {resource.state === 'not-run' && (
        <StatePanel kind="empty" title="No run yet for this workspace" text="Accuracy is shown once a run is recorded for this workspace." />
      )}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No workspace yet" text="Import a package to see accuracy for it." />
      )}
      {resource.state === 'ready' && <AccuracyView data={resource.data} />}
    </div>
  );
}

function AccuracyView({ data }: { data: ScoreboardResponse }) {
  const accuracy = data.accuracy;
  const coverage = data.coverage;
  const eligible = coverage.reduce((total, record) => total + record.eligible, 0);
  const checked = coverage.reduce((total, record) => total + record.checked, 0);
  const unassessed = coverage.reduce((total, record) => total + record.unassessed, 0);
  const unreadable = coverage.reduce((total, record) => total + (record.unreadable_pages ?? []).length, 0);

  return (
    <>
      {data.run_id && <span className="accuracy-run">{`RUN   ${data.run_id}`}</span>}

      {accuracy === null ? (
        <StatePanel kind="empty" title="No accuracy figures" text="This run has no review record yet." />
      ) : (
        <div className="accuracy-grid">
          <section className="accuracy-card" aria-labelledby="accuracy-precision">
            <h2 id="accuracy-precision" className="accuracy-section">Officer-verified precision</h2>
            <p className="accuracy-figure">{accuracy.precision_label}</p>
            <p className="accuracy-body">
              {`Reviewed: ${accuracy.reviewed}. Confirmed: ${accuracy.confirmed}. Not useful: ${accuracy.not_useful}.`}
            </p>
            <p className="accuracy-small" data-testid="reviewed-definition">
              {`Reviewed means a finding with any saved review (confirmed, follow-up, not useful or resolved); the Workbench counts the same. Precision uses only the ${accuracy.confirmed + accuracy.not_useful} confirmed or not useful.`}
            </p>
            {accuracy.interval && (
              <p className="accuracy-body">
                {`95% Wilson interval: ${pct(accuracy.interval[0])} to ${pct(accuracy.interval[1])}.`}
              </p>
            )}
            <p className="accuracy-small">{accuracy.method}</p>
          </section>

          <section className="accuracy-card" aria-labelledby="accuracy-recall">
            <h2 id="accuracy-recall" className="accuracy-section">Recall</h2>
            <p className="accuracy-body">{accuracy.recall_statement}</p>
          </section>

          <section className="accuracy-card accuracy-card--wide" aria-labelledby="accuracy-coverage">
            <h2 id="accuracy-coverage" className="accuracy-section">Coverage and abstention</h2>
            {coverage.length === 0 ? (
              <p className="accuracy-body">No coverage records for this run.</p>
            ) : (
              <p className="accuracy-body">
                {`${checked} of ${eligible} eligible items checked. ${unassessed} unassessed. ${unreadable} unreadable ${plural(unreadable, 'page', 'pages')}.`}
              </p>
            )}
            <Link className="accuracy-link" to="/coverage">Open the coverage record</Link>
          </section>
        </div>
      )}
    </>
  );
}

function pct(value: number): string {
  return `${Math.round(value * 100)}%`;
}
