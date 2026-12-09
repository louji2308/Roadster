import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/kit';
import { Card } from '../components/kit';
import { VerdictBadge } from '../components/kit/Badges';
import { SeverityBadge } from '../components/kit/Badges';
import { StampBand } from '../components/kit/StampBand';
import { Watermark } from '../components/kit/Watermark';
import type { DataMode } from '../design/tokens';
import { SEVERITIES } from '../design/tokens';
import { listFindings, listProjects } from '../api/client';
import type { Finding } from '../api/types';
import { pickWorkspace } from '../api/workspace';

interface WorkbenchProps {
  mode: DataMode;
}

export function Workbench({ mode }: WorkbenchProps) {
  const [filter, setFilter] = useState<{
    severity?: string;
    verdict?: string;
    rule?: string;
    status?: string;
    q?: string;
  }>({});
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    (async () => {
      const project = pickWorkspace((await listProjects()).items);
      setFindings(project ? (await listFindings(project.id, filter)).items : []);
    })()
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [filter]);

  if (loading) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <p>Loading findings...</p>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="page band--white">
        <div className="page__inner">
          <p>{error}</p>
        </div>
      </section>
    );
  }

  return (
    <section className="page band--white" aria-labelledby="workbench-title">
      <div className="page__inner">
        <header className="workbench-header">
          <h1 id="workbench-title" className="section-title">Officer Workbench</h1>
          <p className="muted">
            Data mode: {mode === 'REAL' ? 'REAL' : 'SYNTHETIC'}{' '}
            <Watermark mode={mode} />
          </p>
          <div className="workbench-actions">
            <Button variant="ghost">Clear filters</Button>
            <Button>Export findings</Button>
          </div>
        </header>

        <section className="workbench-filters">
          <div className="filter-group">
            <label htmlFor="filter-severity">Severity</label>
            <select
              id="filter-severity"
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
              onChange={(e) => setFilter({ ...filter, verdict: e.target.value || undefined })}
            >
              <option value="">All</option>
              <option value="CONFLICT">CONFLICT</option>
              <option value="NON_COMPLIANT">NON_COMPLIANT</option>
              <option value="LEGITIMATE_DIFFERENCE">LEGITIMATE_DIFFERENCE</option>
              <option value="INCONCLUSIVE">INCONCLUSIVE</option>
              <option value="AUTHORITY_CONFLICT">AUTHORITY_CONFLICT</option>
              <option value="VERIFIED">VERIFIED</option>
            </select>
          </div>

          <div className="filter-group">
            <label htmlFor="filter-rule">Rule</label>
            <select
              id="filter-rule"
              onChange={(e) => setFilter({ ...filter, rule: e.target.value || undefined })}
            >
              <option value="">All</option>
              <option value="RC-01">RC-01</option>
              <option value="RC-02">RC-02</option>
              <option value="RC-03">RC-03</option>
              <option value="RC-04">RC-04</option>
            </select>
          </div>

          <div className="filter-group">
            <label htmlFor="filter-q">Search</label>
            <input
              id="filter-q"
              type="text"
              placeholder="Search values..."
              onChange={(e) => setFilter({ ...filter, q: e.target.value })}
              defaultValue=""
            />
          </div>
        </section>

        <section className="workbench-grid">
          {findings.length === 0 ? (
            <section className="workbench-empty">
              <p className="muted">No findings match your filters.</p>
            </section>
          ) : (
            findings.map((finding) => (
              <Card key={finding.id} tone="sky" title={finding.rule_id}>
                <div className="card__head">
                  <h3 className="card__title">{finding.rule_id}</h3>
                  <SeverityBadge severity={finding.severity} />
                  <VerdictBadge verdict={finding.verdict} />
                </div>
                <div className="card__body">
                  <p className="muted">{finding.observation_text}</p>
                  <p className="muted small">{finding.family}</p>
                  <Link to={`/findings/${encodeURIComponent(finding.id)}`}>Open finding</Link>
                </div>
              </Card>
            ))
          )}
        </section>

        <StampBand text="MACHINE-GENERATED — FOR OFFICER REVIEW" />
      </div>
    </section>
  );
}

export default Workbench;
