import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { VerdictBadge } from '../components/kit/Badges';
import { StampBand } from '../components/kit/StampBand';
import { Watermark } from '../components/kit/Watermark';
import type { DataMode } from '../design/tokens';
import { getFinding, listFindings, listProjects, reviewFinding } from '../api/client';
import type { Finding as ApiFinding } from '../api/types';
import { pickWorkspace } from '../api/workspace';

interface FindingDetailProps {
  mode: DataMode;
}

function locatorText(loc: ApiFinding['evidence_pair'][0]['location']): string {
  if ('page' in loc) {
    return `page ${loc.page}`;
  }
  return `${loc.sheet}:${loc.cell}`;
}

export function FindingDetail({ mode }: FindingDetailProps) {
  const { id } = useParams<{ id: string }>();
  const [finding, setFinding] = useState<ApiFinding | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notUseful, setNotUseful] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [reason, setReason] = useState<NonNullable<import('../api/types').Review['reason_code']>>('DUPLICATE');

  useEffect(() => {
    if (!id) return;
    getFinding(id)
      .then(setFinding)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
    (async () => {
      const project = pickWorkspace((await listProjects()).items);
      if (!project) return;
      const response = await listFindings(project.id, { status: 'NOT_USEFUL' });
      setNotUseful(response.items.some((item) => item.id === id));
    })().catch((e) => setError(e.message));
  }, [id]);

  if (loading) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <p>Loading finding…</p>
        </div>
      </section>
    );
  }

  if (error || !finding) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <p>{error ?? 'Finding not found'}</p>
        </div>
      </section>
    );
  }

  return (
    <section className="page band--white" aria-labelledby="finding-detail-title">
      <div className="page__inner">
        <header>
          <h1 id="finding-detail-title" className="section-title">
            Finding {finding.id}: {finding.rule_id}
          </h1>
          <p className="muted small">
            Data mode: {mode === 'REAL' ? 'REAL' : 'SYNTHETIC'}
            <Watermark mode={mode} />
          </p>
        </header>
        <div className="evidence-panel">
          <span className="evidence__anchor">
            {finding.evidence_pair[0].doc_id} - {locatorText(finding.evidence_pair[0].location)}
          </span>
          <span className="evidence__value tnum">{finding.values[0].literal}</span>
        </div>
        <div className="evidence-panel">
          <span className="evidence__anchor">
            {finding.evidence_pair[1].doc_id} - {locatorText(finding.evidence_pair[1].location)}
          </span>
          <span className="evidence__value tnum">{finding.values[1].literal}</span>
        </div>
        <div className="detail-right">
          <VerdictBadge verdict={finding.verdict} />
          <StampBand text="MACHINE-GENERATED — FOR OFFICER REVIEW" />
        </div>
        <div className="detail-observation">{finding.observation_text}</div>
        {notUseful && <p>Review status: Not useful</p>}
        <button type="button" onClick={() => setReviewing(true)}>Not useful</button>
        {reviewing && (
          <div>
            <label htmlFor="review-reason">Reason</label>
            <select id="review-reason" value={reason} onChange={(e) => setReason(e.target.value as typeof reason)}>
              <option value="DUPLICATE">Duplicate</option>
              <option value="WRONG_VALUE_READ">Wrong value read</option>
              <option value="LEGIT_DIFFERENCE">Legitimate difference</option>
              <option value="WRONG_GOVERNING_SOURCE">Wrong governing source</option>
              <option value="SUPERSEDED_PROVISION">Superseded provision</option>
              <option value="OUT_OF_SCOPE">Out of scope</option>
              <option value="OTHER">Other</option>
            </select>
            <button type="button" onClick={() => {
              reviewFinding({ finding_id: finding.id, officer: 'Officer', status: 'NOT_USEFUL',
                reason_code: reason, ts: new Date().toISOString() })
                .then(() => { setNotUseful(true); setReviewing(false); })
                .catch((e) => setError(e.message));
            }}>Save review</button>
          </div>
        )}
      </div>
    </section>
  );
}

export default FindingDetail;
