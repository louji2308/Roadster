import { getOverview, isRouteUnavailable } from '../../api/client';
import type { FindingFilter } from '../../api/client';
import type { LabelledCount, OverviewDocument, RunOverviewResponse } from '../../api/types';
import { NOT_RUN_COPY } from '../../api/workspace';
import { StampBand, StatePanel } from '../../components/kit';
import { VERDICT_LABEL } from '../../design/tokens';
import { useProjectResource } from '../coverage/useProjectResource';
import { NOT_REPORTED, severityLabel } from './route-b/format';
import './runOverview.css';

const SEVERITY_TONE: Record<string, string> = {
  CRITICAL: 'var(--severity-critical)',
  MAJOR: 'var(--severity-major)',
  MINOR: 'var(--severity-minor)',
  ADVISORY: 'var(--severity-advisory)',
};

const VERDICT_TONE: Record<string, string> = {
  CONFLICT: 'var(--verdict-conflict)',
  NON_COMPLIANT: 'var(--verdict-non-compliant)',
  LEGITIMATE_DIFFERENCE: 'var(--verdict-legitimate)',
  INCONCLUSIVE: 'var(--verdict-inconclusive)',
  AUTHORITY_CONFLICT: 'var(--verdict-authority-conflict)',
  VERIFIED: 'var(--verdict-verified)',
};

/** Sum of the server's counts for one breakdown. The bar's total is this sum, so segments add to 100%. */
export function sumOf(entries: readonly LabelledCount[]): number {
  return entries.reduce((total, entry) => total + entry.count, 0);
}

/** A segment's width in percent of its breakdown total. Display only; the count itself is the server's. */
export function shareOf(count: number, total: number): number {
  if (total <= 0 || count <= 0) return 0;
  return Math.min(100, (count / total) * 100);
}

/** A family key can filter the list only when it is a rule id the list already offers. */
export function familyRule(key: string, rules: readonly string[]): string | null {
  return rules.includes(key) ? key : null;
}

/** A text value from the API, or the shared "not reported" copy when it is empty. */
export function textOr(value: string | null | undefined): string {
  return value && value.trim() ? value : NOT_REPORTED;
}

interface RunOverviewProps {
  filter: FindingFilter;
  /** Rule ids the findings list offers in its Rule filter. */
  rules: readonly string[];
  /** The workbench's existing filter setter; the strip never sets filters any other way. */
  onFilter: (next: FindingFilter) => void;
}

async function loadOverview(projectId: string): Promise<RunOverviewResponse | null> {
  try {
    return await getOverview(projectId);
  } catch (error) {
    if (isRouteUnavailable(error)) return null;
    throw error;
  }
}

export function RunOverview({ filter, rules, onFilter }: RunOverviewProps) {
  const [resource, retry] = useProjectResource(loadOverview);

  if (resource.state === 'loading') {
    return (
      <section className="run-overview" aria-label="Run overview">
        <StatePanel kind="loading" title="Loading run overview" text="Reading the run's counts from the API." />
      </section>
    );
  }

  if (resource.state === 'error') {
    return (
      <section className="run-overview" aria-label="Run overview">
        <section className="run-overview__alert" role="alert">
          <h2>Run overview unavailable</h2>
          <p>{resource.message}</p>
          <p>The workspace summary and observation register are still available.</p>
          <div>
            <button type="button" onClick={retry}>Try again</button>
          </div>
        </section>
      </section>
    );
  }

  if (resource.state === 'not-run') {
    return (
      <section className="run-overview" aria-label="Run overview">
        <StatePanel kind="empty" title="Not run" text={NOT_RUN_COPY} />
      </section>
    );
  }

  if (resource.state === 'empty') {
    return (
      <section className="run-overview" aria-label="Run overview">
        <StatePanel kind="empty" title="No project loaded" text="Import a project from Intake, then run the check." />
      </section>
    );
  }

  if (resource.data === null) {
    return (
      <section className="run-overview" aria-label="Run overview">
        <p className="run-overview__muted">
          The workspace summary and observation register are available. The detailed run breakdown requires a newer backend.
        </p>
      </section>
    );
  }

  return <OverviewBody overview={resource.data} filter={filter} rules={rules} onFilter={onFilter} />;
}

function OverviewBody({ overview, filter, rules, onFilter }: RunOverviewProps & { overview: RunOverviewResponse }) {
  const { counts, coverage } = overview;
  const pagesTotal = counts.pages_read + counts.pages_unread;
  const severityTotal = sumOf(overview.by_severity);
  const verdictTotal = sumOf(overview.by_verdict);
  const familyTotal = sumOf(overview.by_family);

  return (
    <section className="run-overview" aria-labelledby="run-overview-title">
      <header className="run-overview__head">
        <h2 id="run-overview-title" className="run-overview__title">Run overview</h2>
        <StampBand />
      </header>

      <dl className="run-overview__totals">
        <Total label="Findings" value={String(counts.findings)} />
        <Total label="Documents read" value={`${counts.documents_read} of ${counts.documents_attempted}`} />
        <Total label="Pages read" value={`${counts.pages_read} of ${pagesTotal}`} />
        <Total label="Checked" value={`${coverage.checked} of ${coverage.eligible}`} />
        <Total
          label="Abstentions"
          value={overview.abstentions_recorded ? String(overview.abstentions) : 'not recorded'}
          note="An abstention is not a clean result."
        />
      </dl>

      {counts.findings === 0 ? (
        <p className="run-overview__empty" role="status">
          No findings in this run. This is not a clean result on its own: {coverage.checked} of {coverage.eligible}{' '}
          eligible checks were made and{' '}
          {overview.abstentions_recorded ? `${coverage.abstained} abstained.` : 'abstentions not recorded.'}
        </p>
      ) : (
        <div className="run-overview__breakdowns">
          <Breakdown
            title="Findings by severity"
            entries={overview.by_severity}
            total={severityTotal}
            labelOf={(key) => severityLabel(key)}
            toneOf={(key) => SEVERITY_TONE[key] ?? 'var(--line)'}
            isActive={(key) => filter.severity === key}
            onPick={(key) => onFilter({ ...filter, severity: key })}
          />
          <Breakdown
            title="Findings by verdict"
            entries={overview.by_verdict}
            total={verdictTotal}
            labelOf={(key) => VERDICT_LABEL[key as keyof typeof VERDICT_LABEL] ?? key}
            toneOf={(key) => VERDICT_TONE[key] ?? 'var(--line)'}
            isActive={(key) => filter.verdict === key}
            onPick={(key) => onFilter({ ...filter, verdict: key })}
          />
          <FamilyList entries={overview.by_family} total={familyTotal} rules={rules} filter={filter} onFilter={onFilter} />
        </div>
      )}

      <DocumentTable documents={overview.documents} />
    </section>
  );
}

function Total({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="run-overview__total">
      <dt>{label}</dt>
      <dd>{value}</dd>
      {note && <small>{note}</small>}
    </div>
  );
}

interface BreakdownProps {
  title: string;
  entries: readonly LabelledCount[];
  total: number;
  labelOf: (key: string) => string;
  toneOf: (key: string) => string;
  isActive: (key: string) => boolean;
  onPick: (key: string) => void;
}

/** A proportional bar whose non-zero segments set the workbench filter; the legend lists every entry, zero included. */
function Breakdown({ title, entries, total, labelOf, toneOf, isActive, onPick }: BreakdownProps) {
  return (
    <div className="run-overview__breakdown">
      <h3>{title}</h3>
      <div className="run-overview__bar" role="group" aria-label={title}>
        {entries.filter((entry) => entry.count > 0).map((entry) => (
          <button
            key={entry.key}
            type="button"
            className="run-overview__segment"
            style={{ width: `${shareOf(entry.count, total)}%`, background: toneOf(entry.key) }}
            aria-pressed={isActive(entry.key)}
            aria-label={`${labelOf(entry.key)}: ${entry.count}. Filter the list.`}
            title={`${labelOf(entry.key)}: ${entry.count}`}
            onClick={() => onPick(entry.key)}
          />
        ))}
      </div>
      <ul className="run-overview__legend">
        {entries.map((entry) => (
          <li key={entry.key}>
            <span className="run-overview__swatch" style={{ background: toneOf(entry.key) }} aria-hidden="true" />
            <span>{labelOf(entry.key)}</span>
            <span className="run-overview__count">{entry.count}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

interface FamilyListProps {
  entries: readonly LabelledCount[];
  total: number;
  rules: readonly string[];
  filter: FindingFilter;
  onFilter: (next: FindingFilter) => void;
}

function FamilyList({ entries, total, rules, filter, onFilter }: FamilyListProps) {
  return (
    <div className="run-overview__breakdown">
      <h3>Findings by family</h3>
      {entries.length === 0 ? (
        <p className="run-overview__muted">{NOT_REPORTED}</p>
      ) : (
        <ul className="run-overview__families">
          {entries.map((entry) => {
            const rule = familyRule(entry.key, rules);
            return (
              <li key={entry.key}>
                {rule ? (
                  <button
                    type="button"
                    className="run-overview__family"
                    aria-pressed={filter.rule === rule}
                    onClick={() => onFilter({ ...filter, rule })}
                  >
                    {entry.key}
                  </button>
                ) : (
                  <span>{entry.key}</span>
                )}
                <span className="run-overview__family-bar" aria-hidden="true">
                  <span style={{ width: `${shareOf(entry.count, total)}%` }} />
                </span>
                <span className="run-overview__count">{entry.count}</span>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

function DocumentTable({ documents }: { documents: readonly OverviewDocument[] }) {
  if (documents.length === 0) {
    return <p className="run-overview__muted">No documents are recorded for this run.</p>;
  }
  return (
    <div className="run-overview__documents">
      <h3>Findings per document</h3>
      <table>
        <thead>
          <tr>
            <th scope="col">Document</th>
            <th scope="col">Type</th>
            <th scope="col">Revision</th>
            <th scope="col">Findings</th>
            <th scope="col">Pages read</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((document) => (
            <tr key={document.doc_id}>
              <td>{document.label}</td>
              <td>{textOr(document.document_type)}</td>
              <td>{textOr(document.revision)}</td>
              <td>{document.findings}</td>
              <td>{`${document.pages_read} of ${document.pages_read + document.pages_unread}`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
