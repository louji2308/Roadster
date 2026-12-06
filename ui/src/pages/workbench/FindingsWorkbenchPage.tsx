import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import type { FindingFilter } from '../../api/client';
import type { Finding } from '../../api/types';
import { SEVERITIES, VERDICTS } from '../../design/tokens';
import { SeverityBadge, StampBand, StatePanel, VerdictBadge, Watermark } from '../../components/kit';
import { loadFindings } from './findingData';
import type { FindingsResult } from './findingData';

export function FindingsWorkbenchPage() {
  const [filter, setFilter] = useState<FindingFilter>({});
  const [result, setResult] = useState<FindingsResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    loadFindings(filter).then((next) => {
      if (!active) return;
      setResult(next);
      setLoading(false);
    });
    return () => {
      active = false;
    };
  }, [filter]);

  const rules = useMemo(() => {
    const ids = new Set<string>(result?.items.map((f: Finding) => f.rule_id) ?? []);
    return [...ids].sort();
  }, [result]);

  if (loading && !result) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <StatePanel kind="loading" title="Loading findings" text="Reading the latest run from the API." />
        </div>
      </section>
    );
  }

  const items = result?.items ?? [];

  return (
    <section className="page band--white" aria-labelledby="workbench-title">
      <div className="page__inner">
        <header className="workbench-header">
          <h1 id="workbench-title" className="section-title">Officer Workbench</h1>
          {result && (
            <p className="muted">
              Data mode: {result.mode} <Watermark mode={result.mode} />
            </p>
          )}
          {result?.source === 'FIXTURE' && (
            <p className="muted small" role="note">
              Showing synthetic fixtures: no pipeline output is available yet
              {result.error ? ` (${result.error})` : ''}.
            </p>
          )}
        </header>

        <form className="workbench-filters" onSubmit={(e) => e.preventDefault()}>
          <div className="filter-group">
            <label htmlFor="filter-severity">Severity</label>
            <select
              id="filter-severity"
              value={filter.severity ?? ''}
              onChange={(e) => setFilter({ ...filter, severity: e.target.value || undefined })}
            >
              <option value="">All</option>
              {SEVERITIES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div className="filter-group">
            <label htmlFor="filter-verdict">Verdict</label>
            <select
              id="filter-verdict"
              value={filter.verdict ?? ''}
              onChange={(e) => setFilter({ ...filter, verdict: e.target.value || undefined })}
            >
              <option value="">All</option>
              {VERDICTS.map((v) => (
                <option key={v} value={v}>{v}</option>
              ))}
            </select>
          </div>
          <div className="filter-group">
            <label htmlFor="filter-rule">Rule</label>
            <select
              id="filter-rule"
              value={filter.rule ?? ''}
              onChange={(e) => setFilter({ ...filter, rule: e.target.value || undefined })}
            >
              <option value="">All</option>
              {rules.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
          <div className="filter-group">
            <label htmlFor="filter-q">Search</label>
            <input
              id="filter-q"
              type="search"
              placeholder="Search values or observations"
              value={filter.q ?? ''}
              onChange={(e) => setFilter({ ...filter, q: e.target.value || undefined })}
            />
          </div>
          <div className="workbench-actions">
            <button type="button" className="btn btn--ghost" onClick={() => setFilter({})}>
              Clear filters
            </button>
          </div>
        </form>

        {items.length === 0 ? (
          <StatePanel
            kind="empty"
            title="No findings match"
            text="Clear the filters, or run a check from Intake to produce findings."
            actionLabel="Clear filters"
            onAction={() => setFilter({})}
          />
        ) : (
          <ol className="workbench-grid" aria-label="Findings">
            {items.map((finding) => (
              <li key={finding.id} className="finding-row">
                <Link to={`/findings/${encodeURIComponent(finding.id)}`} aria-label={`Open finding ${finding.rule_id}`}>
                  <span className="finding-row__rule">{finding.rule_id}</span>
                  <SeverityBadge severity={finding.severity} />
                  <VerdictBadge verdict={finding.verdict} />
                </Link>
                <p className="muted">{finding.observation_text}</p>
                <p className="muted small">
                  {finding.family} · confidence {finding.confidence.toFixed(2)}
                </p>
              </li>
            ))}
          </ol>
        )}

        <StampBand />
      </div>
    </section>
  );
}

export default FindingsWorkbenchPage;
