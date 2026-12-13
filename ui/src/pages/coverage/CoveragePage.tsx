
import { Link } from 'react-router-dom';
import { getCoverage, getOverview } from '../../api/client';
import { documentName, documentNames, pageClassLabel } from '../../api/labels';
import type { CoverageRecord, CoverageResponse, DocumentCoverageRecord } from '../../api/types';
import { StampBand, StatePanel } from '../../components/kit';
import { plural, useProjectResource } from './useProjectResource';
import { AbstentionsPanel } from './AbstentionsPanel';
import { MACHINE_GENERATED_COPY } from './TemplateCanvas';
import './coverage.css';

interface CoverageScreen {
  coverage: CoverageResponse;
  /** Document id to file name, from the run overview; empty when the overview is unavailable. */
  names: Map<string, string>;
}

async function loadCoverageScreen(projectId: string): Promise<CoverageScreen> {
  const [coverage, overview] = await Promise.all([
    getCoverage(projectId),
    getOverview(projectId).then((value) => value, () => null),
  ]);
  return { coverage, names: documentNames(overview?.documents) };
}

export function CoveragePage() {
  const [resource, retry] = useProjectResource(loadCoverageScreen);
  return (
    <div className="coverage-page">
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
      {resource.state === 'ready' && resource.data.coverage.records.length === 0 && (
        <StatePanel kind="empty" title="No coverage records" text="The run recorded no coverage records." />
      )}
      {resource.state === 'ready' && resource.data.coverage.records.length > 0 && (
        <CoverageRecordView data={resource.data.coverage} names={resource.data.names} />
      )}
      <AbstentionsPanel />
    </div>
  );
}

function CoverageRecordView({ data, names }: { data: CoverageResponse; names: ReadonlyMap<string, string> }) {
  const records = data.records;
  const documents = data.documents ?? [];
  const unreadCount = documents.length > 0
    ? documents.reduce((sum, document) => sum + unreadablePages(document).length, 0)
    : new Set(records.flatMap((record) => unreadablePages(record))).size;
  // The headline reads the Rules table below (and the Workbench's "Checked n of m"): one source, counted in items.
  // A rule's items are the pages and sheets of the documents it reads, so one page can count under several rules.
  const unassessedCount = records.reduce((sum, record) => sum + record.unassessed, 0);
  const eligibleCount = records.reduce((sum, record) => sum + record.eligible, 0);
  // The Document table counts every page, sheet or document unit once. It is a different unit, so it is reported on its own line.
  const documentUnassessed = documents.reduce((sum, document) => sum + document.unassessed, 0);

  const title = unreadCount > 0
    ? `${unreadCount} ${plural(unreadCount, 'page was', 'pages were')} not read`
    : unassessedCount > 0
      ? `${unassessedCount} eligible ${plural(unassessedCount, 'item was', 'items were')} not checked`
      : eligibleCount === 0
        ? 'No rule had an eligible input in this run'
        : 'Every eligible item was checked';
  const lede = unreadCount > 0
    ? 'Unreadable pages are listed by rule and by document below.'
    : unassessedCount > 0
      ? 'Unassessed items stay open in this review and are listed below.'
      : eligibleCount === 0
        ? 'Every rule shows zero eligible inputs, so no rule result is claimed for this run.'
        : 'No eligible item was left unassessed.';
  const documentNote = unreadCount === 0 && unassessedCount === 0 && documentUnassessed > 0
    ? `${documentUnassessed} ${plural(documentUnassessed, 'unit', 'units')} (pages, sheets or whole documents) in the Document table ${plural(documentUnassessed, 'was', 'were')} not read; no rule reads ${plural(documentUnassessed, 'it', 'them')}.`
    : null;

  return (
    <>
      <h2 className="coverage-headline">{title}</h2>
      <p className="coverage-lede">{lede}</p>
      {documentNote && <p className="coverage-lede" data-testid="coverage-document-note">{documentNote}</p>}
      <p className="coverage-note" data-testid="coverage-units">
        Units: the Rules table counts items, meaning the pages and sheets of the documents each rule reads, so one page can count
        under several rules. The Document table counts every page, sheet or document once.
      </p>

      <h3 className="coverage-section">Rules</h3>
      <table className="coverage-table">
        <thead>
          <tr>
            <th scope="col">Rule</th>
            <th scope="col" className="coverage-num">Eligible (items)</th>
            <th scope="col" className="coverage-num">Checked (items)</th>
            <th scope="col" className="coverage-num">Unassessed (items)</th>
            <th scope="col" className="coverage-num">Reviewed (findings)</th>
            <th scope="col">Unreadable pages</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <RuleRow key={record.rule_id} record={record} />
          ))}
        </tbody>
      </table>

      <h3 className="coverage-section">Pages</h3>
      {(data.pages ?? []).length > 0 ? (
        <table className="coverage-table">
          <thead>
            <tr>
              <th scope="col">Page class</th>
              <th scope="col" className="coverage-num">Processed</th>
              <th scope="col" className="coverage-num">Unreadable</th>
              <th scope="col" className="coverage-num">Not requested</th>
            </tr>
          </thead>
          <tbody>
            {(data.pages ?? []).map((row) => (
              <tr key={row.page_class} data-page-class={row.page_class}>
                <td className="coverage-doc" title={row.page_class}>{pageClassLabel(row.page_class)}</td>
                <td className="coverage-num">{row.processed}</td>
                <td className="coverage-num">{row.unreadable}</td>
                <td className="coverage-num">{row.not_requested}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="coverage-note">The run recorded no page map, so pages are not classified.</p>
      )}
      {(data.unassessed_pages ?? []).length > 0 && (
        <ul className="coverage-page-list">
          {(data.unassessed_pages ?? []).map((page) => (
            <li key={`${page.doc_id}-${page.page}`}>
              <span className="coverage-doc" title={page.doc_id}>{documentName(page.doc_id, names)}</span> page {page.page} ({pageClassLabel(page.page_class)}): {page.reason}
            </li>
          ))}
        </ul>
      )}

      <h3 className="coverage-section">Document</h3>
      {documents.length > 0 ? (
        <table className="coverage-table">
          <thead>
            <tr>
              <th scope="col">Document</th>
              <th scope="col" className="coverage-num">Eligible (units)</th>
              <th scope="col" className="coverage-num">Checked (units)</th>
              <th scope="col" className="coverage-num">Unassessed (units)</th>
              <th scope="col">Unreadable pages</th>
              <th scope="col">Flags</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <DocumentRow key={document.doc_id} document={document} names={names} />
            ))}
          </tbody>
        </table>
      ) : (
        <p className="coverage-note">The run recorded no per-document coverage.</p>
      )}

      <div className="coverage-links">
        <Link to="/accuracy">View assurance</Link>
        <Link to="/intake">Inspect package</Link>
      </div>
    </>
  );
}

function RuleRow({ record }: { record: CoverageRecord }) {
  const pages = unreadablePages(record);
  return (
    <tr data-rule={record.rule_id}>
      <td className="coverage-doc" title={record.rule_id}>{record.rule_id}</td>
      <td className="coverage-num">{record.eligible}</td>
      <td className="coverage-num">{record.checked}</td>
      <td className="coverage-num">
        {record.unassessed}
        {record.unassessed_reason && <span className="coverage-reason">{record.unassessed_reason}</span>}
      </td>
      <td className="coverage-num">{record.reviewed}</td>
      <td>{pages.length > 0 ? pages.join(', ') : 'None'}</td>
    </tr>
  );
}

function DocumentRow({ document, names }: { document: DocumentCoverageRecord; names: ReadonlyMap<string, string> }) {
  const pages = unreadablePages(document);
  const flags = flagsOf(document);
  return (
    <tr data-document={document.doc_id}>
      <td className="coverage-doc" title={document.doc_id}>{documentName(document.doc_id, names)}</td>
      <td className="coverage-num">{document.eligible}</td>
      <td className="coverage-num">{document.checked}</td>
      <td className="coverage-num">{document.unassessed}</td>
      <td>{pages.length > 0 ? pages.join(', ') : 'None'}</td>
      <td>
        {flags.length > 0 ? flags.map((flag) => <span key={flag} className="coverage-flag">{flag}</span>) : 'None'}
      </td>
    </tr>
  );
}

function unreadablePages(record: { unreadable_pages?: number[] }): number[] {
  return record.unreadable_pages ?? [];
}

function flagsOf(document: DocumentCoverageRecord): string[] {
  const flags: string[] = [];
  if (document.type_unconfirmed) {
    flags.push('Document type not confirmed');
  }
  const blocked = document.blocked_findings ?? 0;
  if (blocked > 0) {
    flags.push(`${blocked} ${plural(blocked, 'finding', 'findings')} blocked`);
  }
  return flags;
}
