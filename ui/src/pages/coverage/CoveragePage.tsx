import { Link } from 'react-router-dom';
import { getCoverage } from '../../api/client';
import type { CoverageRecord, CoverageResponse } from '../../api/types';
import { StampBand, StatePanel, Watermark } from '../../components/kit';
import { plural, useProjectResource } from './useProjectResource';
import { MACHINE_GENERATED_COPY } from './TemplateCanvas';
import './coverage.css';

export function CoveragePage() {
  const [resource, retry] = useProjectResource(getCoverage);
  return (
    <div className="coverage-page watermark-host">
      <StampBand text={MACHINE_GENERATED_COPY} />
      <span className="coverage-eyebrow">COVERAGE   /   INSPECTION RECORD</span>
      <h1 className="coverage-title">Coverage record</h1>
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading coverage" text="Reading the coverage record from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Coverage could not load" text={resource.message} actionLabel="Retry" onAction={retry} />
      )}
      {resource.state === 'not-run' && (
        <StatePanel kind="empty" title="No run yet for this workspace" text="Run the package to produce a coverage record." />
      )}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No coverage yet" text="Import a package to produce a coverage record." />
      )}
      {resource.state === 'ready' && resource.data.records.length === 0 && (
        <StatePanel kind="empty" title="No coverage records" text="The run recorded no coverage records." />
      )}
      {resource.state === 'ready' && resource.data.records.length > 0 && <CoverageRecordView data={resource.data} />}
    </div>
  );
}

function CoverageRecordView({ data }: { data: CoverageResponse }) {
  const records = data.records;
  const eligible = sum(records, (record) => record.eligible);
  const checked = sum(records, (record) => record.checked);
  const unassessed = sum(records, (record) => record.unassessed);
  const reviewed = sum(records, (record) => record.reviewed);
  const unreadable = sum(records, (record) => unreadablePages(record).length);

  const title =
    unreadable === 0 ? 'Every page was read' : `${unreadable} ${plural(unreadable, 'page', 'pages')} could not be read`;
  const lede =
    unassessed === 0
      ? 'No eligible item was left unassessed.'
      : `${unassessed} eligible ${plural(unassessed, 'item', 'items')} could not be assessed and stay unassessed in this review.`;

  return (
    <>
      <Watermark mode={data.mode} />
      <h2 className="coverage-headline">{title}</h2>
      <p className="coverage-lede">{lede}</p>
      <p className="coverage-summary">
        {`${records.length} ${plural(records.length, 'document', 'documents')} · ${eligible} eligible · ${checked} checked · ${reviewed} reviewed`}
      </p>

      <table className="coverage-table">
        <thead>
          <tr>
            <th scope="col">Document</th>
            <th scope="col" className="coverage-num">Eligible</th>
            <th scope="col" className="coverage-num">Checked</th>
            <th scope="col" className="coverage-num">Unassessed</th>
            <th scope="col" className="coverage-num">Reviewed</th>
            <th scope="col">Unreadable pages</th>
            <th scope="col">Flags</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <CoverageRow key={record.rule_id} record={record} />
          ))}
        </tbody>
      </table>
      <p className="coverage-note">
        Records are per document until per-rule coverage is available. Unreadable pages are named for each document.
      </p>

      <div className="coverage-links">
        <Link to="/accuracy">View assurance</Link>
        <Link to="/intake">Inspect package</Link>
      </div>
    </>
  );
}

function CoverageRow({ record }: { record: CoverageRecord }) {
  const pages = unreadablePages(record);
  const flags = flagsOf(record);
  return (
    <tr data-document={record.rule_id}>
      <td className="coverage-doc" title={record.rule_id}>{record.rule_id}</td>
      <td className="coverage-num">{record.eligible}</td>
      <td className="coverage-num">{record.checked}</td>
      <td className="coverage-num">{record.unassessed}</td>
      <td className="coverage-num">{record.reviewed}</td>
      <td>{pages.length > 0 ? pages.join(', ') : 'None'}</td>
      <td>
        {flags.length > 0 ? flags.map((flag) => <span key={flag} className="coverage-flag">{flag}</span>) : 'None'}
      </td>
    </tr>
  );
}

function unreadablePages(record: CoverageRecord): number[] {
  return record.unreadable_pages ?? [];
}

function flagsOf(record: CoverageRecord): string[] {
  const flags: string[] = [];
  if (record.type_unconfirmed) {
    flags.push('Document type not confirmed');
  }
  const blocked = record.blocked_findings ?? 0;
  if (blocked > 0) {
    flags.push(`${blocked} ${plural(blocked, 'finding', 'findings')} blocked`);
  }
  return flags;
}

function sum(records: CoverageRecord[], value: (record: CoverageRecord) => number): number {
  return records.reduce((total, record) => total + value(record), 0);
}
