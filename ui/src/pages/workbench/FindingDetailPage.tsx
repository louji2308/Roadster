import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import type { Finding } from '../../api/types';
import { SkepticChips, SeverityBadge, StampBand, StatePanel, VerdictBadge, Watermark } from '../../components/kit';
import type { Refutation } from '../../components/kit';
import { FindingEvidence } from '../../components/evidence/FindingEvidence';
import { ReviewActions } from '../../components/evidence/ReviewActions';
import { VerdictNote } from '../../components/evidence/VerdictNote';
import { loadFinding } from './findingData';
import type { FindingResult } from './findingData';

export interface FindingDetailPageProps {
  findingId?: string;
}

export function FindingDetailPage({ findingId }: FindingDetailPageProps) {
  const params = useParams<{ id: string }>();
  const id = findingId ?? params.id ?? '';
  const [result, setResult] = useState<FindingResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setResult(null);
    setError(null);
    loadFinding(id)
      .then((next) => active && setResult(next))
      .catch((e: unknown) => active && setError(e instanceof Error ? e.message : 'Finding not found'));
    return () => {
      active = false;
    };
  }, [id]);

  if (error) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <StatePanel kind="error" title="Finding unavailable" text={error} />
          <Link to="/workbench">Back to workbench</Link>
        </div>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <StatePanel kind="loading" title="Loading finding" text="Reading the evidence pair." />
        </div>
      </section>
    );
  }

  return (
    <FindingDetailView
      finding={result.finding}
      source={result.source}
      mode={result.mode}
      reviewStatus={result.reviewStatus}
    />
  );
}

function FindingDetailView({
  finding,
  source,
  mode,
  reviewStatus,
}: { finding: Finding } & Pick<FindingResult, 'source' | 'mode' | 'reviewStatus'>) {
  const fixture = source === 'FIXTURE';
  return (
    <section className="page band--white" aria-labelledby="finding-detail-title">
      <div className="page__inner">
        <Link to="/workbench">Back to workbench</Link>
        <header>
          <h1 id="finding-detail-title" className="section-title">
            Finding {finding.rule_id} · {finding.id}
          </h1>
          <p className="muted small">
            Data mode: {mode} <Watermark mode={mode} />
          </p>
          <div className="workbench-actions">
            <SeverityBadge severity={finding.severity} />
            <VerdictBadge verdict={finding.verdict} />
          </div>
        </header>

        <h2 className="state-panel__title">Evidence pair</h2>
        <FindingEvidence finding={finding} />
        <VerdictNote finding={finding} />

        <section aria-labelledby="finding-action-title">
          <h2 id="finding-action-title" className="state-panel__title">Suggested action</h2>
          <p>{finding.suggested_action}</p>
          <p className="muted small">{finding.observation_text}</p>
          <dl className="muted small">
            <dt>Governing source</dt>
            <dd>{finding.governing_source ?? 'none recorded'}</dd>
            <dt>Provision</dt>
            <dd>{finding.provision_ref ?? 'none recorded'}</dd>
            <dt>Model stamp</dt>
            <dd>
              rule {finding.model_stamp.rule_version} · engine {finding.model_stamp.engine_version}
              {finding.model_stamp.model_version ? ` · model ${finding.model_stamp.model_version}` : ''}
            </dd>
            <dt>Confidence</dt>
            <dd>{finding.confidence.toFixed(2)} (calibrated; changes confidence only, never severity)</dd>
          </dl>
        </section>

        <section aria-labelledby="finding-skeptic-title">
          <h2 id="finding-skeptic-title" className="state-panel__title">Skeptic checks</h2>
          <SkepticChips refutations={finding.refutations as unknown as Refutation[]} />
        </section>

        <ReviewActions
          key={finding.id}
          findingId={finding.id}
          initialStatus={reviewStatus}
          disabled={fixture}
          disabledReason="Review needs a pipeline run. These are synthetic fixtures, so nothing is saved."
        />

        <StampBand />
      </div>
    </section>
  );
}

export default FindingDetailPage;
