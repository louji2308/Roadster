import type { Finding, ReviewTrailItem } from '../../api/types';
import { SkepticChips } from '../../components/kit';
import { useReadable } from '../../api/DocNames';
import { VERDICT_LABEL } from '../../design/tokens';
import type { ReviewStatus } from '../../design/tokens';
import { formatSavedAt, NOT_REPORTED, reviewLabel, reviewOfficer } from './route-b/format';

export function FindingFacts({
  finding,
  status,
  review = null,
}: {
  finding: Finding;
  status: ReviewStatus;
  /** The finding's saved review with its officer and time; null when it has none or the API has no review trail. */
  review?: ReviewTrailItem | null;
}) {
  const stamp = finding.model_stamp;
  const readable = useReadable();
  return (
    <section className="rb-facts" aria-labelledby="finding-facts-title">
      <h2 id="finding-facts-title">Finding facts</h2>
      <dl>
        <div className="rb-facts__wide">
          <dt>Observation</dt>
          <dd>{finding.observation_text ? readable(finding.observation_text) : NOT_REPORTED}</dd>
        </div>
        <div>
          <dt>Rule</dt>
          <dd>{finding.rule_id || NOT_REPORTED}</dd>
        </div>
        <div>
          <dt>Family</dt>
          <dd>{finding.family || NOT_REPORTED}</dd>
        </div>
        <div>
          <dt>Verdict</dt>
          <dd>{VERDICT_LABEL[finding.verdict] ?? finding.verdict}</dd>
        </div>
        <div>
          <dt>Severity</dt>
          <dd>{finding.severity}</dd>
        </div>
        <div>
          <dt>Confidence</dt>
          <dd>
            {finding.confidence_level} · categorical level, not a probability. HIGH needs two agreeing reads and no
            refuted check; the badge on each source says only how that one value was read.
          </dd>
        </div>
        <div>
          <dt>Governing source</dt>
          <dd>{finding.governing_source || 'not determined'}</dd>
        </div>
        <div>
          <dt>Provision</dt>
          <dd>{finding.provision_ref || NOT_REPORTED}</dd>
        </div>
        <div>
          <dt>Suggested action</dt>
          <dd>{finding.suggested_action || NOT_REPORTED}</dd>
        </div>
        <div>
          <dt>Review status</dt>
          <dd>{reviewLabel(status)}</dd>
        </div>
        {status !== 'OPEN' && (
          <>
            <div>
              <dt>Reviewed by</dt>
              <dd>{reviewOfficer(review?.officer)}</dd>
            </div>
            <div>
              <dt>Reviewed at</dt>
              <dd>{formatSavedAt(review?.saved_at)}</dd>
            </div>
          </>
        )}
        <div>
          <dt>Model stamp</dt>
          <dd>
            rule {stamp.rule_version || NOT_REPORTED} · engine {stamp.engine_version || NOT_REPORTED} · model{' '}
            {stamp.model_version || NOT_REPORTED}
          </dd>
        </div>
      </dl>
      <h3>Skeptic refutation results</h3>
      {finding.refutations.length > 0 ? <SkepticChips refutations={finding.refutations} /> : <p>{NOT_REPORTED}</p>}
    </section>
  );
}
