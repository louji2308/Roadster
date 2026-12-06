import { Link } from 'react-router-dom';
import { getCoverage } from '../../api/client';
import { NOT_RUN_COPY } from '../../api/workspace';
import type { CoverageRecord, CoverageResponse } from '../../api/types';
import { StampBand, StatePanel, Watermark } from '../../components/kit';
import { plural, useProjectResource } from './useProjectResource';
import { COVERAGE_SHAPES } from './coverage-shapes';
import { LINK_STYLE, LiveText, MACHINE_GENERATED_COPY, TemplateCanvas } from './TemplateCanvas';

const CANVAS_HEIGHT = 1070;
const BAR_X = 261;
const BAR_W = 305;

export function CoveragePage() {
  const [resource, retry] = useProjectResource(getCoverage);
  return (
    <div className="coverage-page">
      <StampBand text={MACHINE_GENERATED_COPY} />
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading coverage" text="Reading the coverage record from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Coverage could not load" text={resource.message} actionLabel="Retry" onAction={retry} />
      )}
      {resource.state === 'not-run' && <StatePanel kind="empty" title="Not run" text={NOT_RUN_COPY} />}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No coverage yet" text="Import a package to produce a coverage record." />
      )}
      {resource.state === 'ready' && resource.data.records.length === 0 && (
        <StatePanel kind="empty" title="No coverage yet" text="Run a validation to produce a coverage record." />
      )}
      {resource.state === 'ready' && resource.data.records.length > 0 && <CoverageCertificate data={resource.data} />}
    </div>
  );
}

function CoverageCertificate({ data }: { data: CoverageResponse }) {
  const records = data.records;
  const synthetic = data.mode === 'SYNTHETIC';
  const modeLabel = synthetic ? 'SYNTHETIC' : 'REAL';
  const unreadRows = records.filter((record) => pagesOf(record).length > 0);
  const unreadPages = new Set(records.flatMap(pagesOf)).size;
  const unassessed = records.reduce((sum, record) => sum + record.unassessed, 0);
  const eligible = records.reduce((sum, record) => sum + record.eligible, 0);

  const title =
    unreadPages === 0
      ? 'Every page was read'
      : `${unreadPages} ${plural(unreadPages, 'page', 'pages')} could not be read`;
  const lede =
    unreadPages === 0
      ? `No page was unread. ${unassessed} unassessed ${plural(unassessed, 'item', 'items')} remain in this review.`
      : `${unreadPages} unread ${plural(unreadPages, 'page', 'pages')} and ${unassessed} unassessed ${plural(unassessed, 'item', 'items')} limit this review. The remaining checks continued.`;

  const bars = records.map((record, index) => {
    const y = 462 + 50 * index;
    const ratio = record.eligible > 0 ? Math.min(1, record.checked / record.eligible) : 0;
    return (
      <g key={record.rule_id}>
        <rect x={BAR_X} y={y} width={BAR_W} height={11} fill="#ffe078" />
        <rect x={BAR_X} y={y} width={BAR_W * ratio} height={11} fill="#dceeff" />
      </g>
    );
  });

  const separators = unreadRows.slice(0, -1).map((_, index) => (
    <rect key={index} x={804} y={562 + 72 * index} width={548} height={1} fill="#bdccc6" />
  ));

  return (
    <>
      <Watermark mode={data.mode} />
      <TemplateCanvas height={CANVAS_HEIGHT} shapes={COVERAGE_SHAPES} overlay={<>{bars}{separators}</>}>
        <LiveText x={64} y={156} w={253} h={16} family="mono" size={13} weight={500} color="#50605a">
          COVERAGE   /   INSPECTION RECORD
        </LiveText>
        <LiveText x={62} y={181} w={678} h={67} family="lilita" size={54} weight={400} color="#202722">
          {title}
        </LiveText>
        <LiveText x={65} y={257} w={837} h={25} family="grotesk" size={20} weight={400} color="#50605a">
          {lede}
        </LiveText>

        <LiveText x={90} y={351} w={273} h={31} family="happy" size={25} weight={400} color="#202722">
          Coverage by rule family
        </LiveText>
        <LiveText x={90} y={403} w={190} h={16} family="mono" size={13} weight={500} color="#50605a">
          CHECKED / ELIGIBLE ITEMS
        </LiveText>
        {records.map((record, index) => (
          <RuleRow key={record.rule_id} record={record} index={index} />
        ))}
        <LiveText x={90} y={690} w={385} h={20} family="grotesk" size={16} weight={400} color="#50605a">
          Gold marks eligible items without a completed check.
        </LiveText>

        <LiveText x={805} y={352} w={206} h={16} family="mono" size={13} weight={500} color="#ae351d">
          MANUAL INSPECTION REQUIRED
        </LiveText>
        <LiveText x={805} y={387} w={279} h={31} family="happy" size={25} weight={400} color="#202722">
          Pages we could not read
        </LiveText>
        <LiveText x={816} y={462} w={50} h={16} family="mono" size={13} weight={500} color="#50605a">
          RULE
        </LiveText>
        <LiveText x={1008} y={462} w={42} h={16} family="mono" size={13} weight={500} color="#50605a">
          PAGES
        </LiveText>
        <LiveText x={1090} y={462} w={50} h={16} family="mono" size={13} weight={500} color="#50605a">
          REASON
        </LiveText>
        {unreadRows.length === 0 && (
          <LiveText x={816} y={516} w={400} h={20} family="grotesk" size={16} weight={400} color="#202722">
            No unreadable pages reported.
          </LiveText>
        )}
        {unreadRows.map((record, index) => {
          const y = 516 + 72 * index;
          return (
            <span key={record.rule_id}>
              <LiveText x={816} y={y} w={160} h={20} family="grotesk" size={16} weight={400} color="#202722">
                {record.rule_id}
              </LiveText>
              <LiveText x={1008} y={y} w={70} h={20} family="grotesk" size={16} weight={400} color="#202722">
                {pagesOf(record).join(', ')}
              </LiveText>
              <LiveText x={1090} y={y} w={230} h={20} family="grotesk" size={16} weight={400} color="#202722">
                Reason not reported
              </LiveText>
            </span>
          );
        })}
        <LiveText x={822} y={670} w={121} h={20} family="grotesk" size={16} weight={700} color="#202722">
          <Link to="/intake" style={LINK_STYLE}>Inspect package</Link>
        </LiveText>

        <LiveText x={87} y={783} w={237} h={16} family="mono" size={13} weight={500} color="#50605a">
          {`COVERAGE RECORD   /   ${modeLabel}`}
        </LiveText>
        <LiveText x={87} y={816} w={470} h={32} family="happy" size={26} weight={400} color="#202722">
          Coverage records the limits of this run.
        </LiveText>
        <LiveText x={87} y={861} w={596} h={21} family="grotesk" size={17} weight={400} color="#50605a">
          {`${synthetic ? 'Synthetic package' : 'Package'} · ${records.length} ${plural(records.length, 'rule', 'rules')} · ${eligible} eligible ${plural(eligible, 'item', 'items')}`}
        </LiveText>
        <LiveText x={81} y={948} w={148} h={20} family="grotesk" size={16} weight={700} color="#ffffff">
          <Link to="/accuracy" style={LINK_STYLE}>View assurance</Link>
        </LiveText>
        <LiveText x={333} y={948} w={158} h={20} family="grotesk" size={16} weight={700} color="#202722">
          <Link to="/workbench" style={LINK_STYLE}>Inspect unread pages</Link>
        </LiveText>

        <LiveText x={64} y={1024} w={676} h={17} family="grotesk" size={14} weight={400} color="#50605a">
          Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement.
        </LiveText>
        <LiveText x={933} y={1015} w={299} h={16} family="mono" size={13} weight={500} color="#202722">
          {`ROADSTER   /   COVERAGE   /   ${modeLabel}`}
        </LiveText>
        <LiveText x={933} y={1038} w={312} h={16} family="grotesk" size={13} weight={500} color="#50605a">
          Drawn by Roadster   ·   Checked by officer  __________
        </LiveText>
      </TemplateCanvas>
    </>
  );
}

function RuleRow({ record, index }: { record: CoverageRecord; index: number }) {
  const y = 451 + 50 * index;
  return (
    <>
      <LiveText x={90} y={y + 1} w={129} h={21} family="grotesk" size={17} weight={400} color="#202722">
        {record.rule_id}
      </LiveText>
      <LiveText x={596} y={y} w={71} h={20} family="mono" size={16} weight={500} color="#202722">
        {`${record.checked} / ${record.eligible}`}
      </LiveText>
    </>
  );
}

function pagesOf(record: CoverageRecord): number[] {
  return record.unreadable_pages ?? [];
}
