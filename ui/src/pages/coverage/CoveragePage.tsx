import { Card, StampBand, StatePanel, Watermark } from '../../components/kit';
import { UI_FIXTURES } from '../../fixtures';
import type { DataMode } from '../../design/tokens';

export interface CoverageRecord {
  rule_id: string;
  eligible: number;
  checked: number;
  reviewed: number;
  unassessed: number;
  unreadable_pages: number[];
}

export interface CoveragePayload {
  mode: DataMode;
  run_id?: string | null;
  coverage: CoverageRecord[];
}

export function coverageFixtures(): CoveragePayload[] {
  return UI_FIXTURES.filter((f) => f.kind === 'coverage').map(
    (f) => f.payload as unknown as CoveragePayload,
  );
}

export function coveragePercent(record: CoverageRecord): number {
  if (record.eligible <= 0) return 0;
  return Math.round((record.checked / record.eligible) * 1000) / 10;
}

export const EXPORT_LINKS = [
  { href: '/api/export/letter.docx', label: 'Export letter (.docx)' },
  { href: '/api/export/workbook.xlsx', label: 'Export workbook (.xlsx)' },
] as const;

export function CoveragePage() {
  const runs = coverageFixtures();
  return (
    <main className="coverage-page">
      <StampBand />
      <h1 className="display-title">Coverage certificate</h1>
      <p>Every rule states what it checked, what it could not read and what it left unassessed. Nothing is hidden.</p>
      {runs.length === 0 && (
        <StatePanel kind="empty" title="No coverage yet" text="Run a validation to produce a coverage certificate." />
      )}
      {runs.map((run, runIndex) => (
        <Card
          key={run.run_id ?? `run-${runIndex}`}
          eyebrow={run.run_id ?? 'run'}
          title="Rule coverage"
          tone="sky"
          footnote="MACHINE-GENERATED — FOR OFFICER REVIEW"
        >
          <Watermark mode={run.mode} />
          <table className="coverage-table">
            <thead>
              <tr>
                <th>Rule</th>
                <th>Eligible</th>
                <th>Checked</th>
                <th>Reviewed</th>
                <th>Unassessed</th>
                <th>Unreadable pages</th>
                <th>Coverage</th>
              </tr>
            </thead>
            <tbody>
              {run.coverage.map((record) => (
                <tr key={record.rule_id} data-rule={record.rule_id}>
                  <td>{record.rule_id}</td>
                  <td className="tnum">{record.eligible}</td>
                  <td className="tnum">{record.checked}</td>
                  <td className="tnum">{record.reviewed}</td>
                  <td className="tnum">{record.unassessed}</td>
                  <td>{record.unreadable_pages.length ? record.unreadable_pages.join(', ') : '—'}</td>
                  <td className="tnum">{coveragePercent(record)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      ))}
      <nav className="export-links" aria-label="Exports">
        {EXPORT_LINKS.map((link) => (
          <a key={link.href} className="btn btn--filled" href={link.href} download>
            {link.label}
          </a>
        ))}
      </nav>
    </main>
  );
}
