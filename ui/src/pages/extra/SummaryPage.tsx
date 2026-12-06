import { Link, useSearchParams } from 'react-router-dom';
import type { Loadable } from '../landing/template/serverState';
import type { TextOverrides } from '../landing/template/types';
import { formatRate, loadSummary, plural, useLoad, type ProjectSnapshot, type SummaryData } from './data';
import { ExtraScreen, headerFor, PreviewImage, StateBanner, valueText } from './shell';
import { valleySummary } from './template/screens/valley-summary';
import summaryCut from '../../assets/summary-cut.webp';

/** One value from the selected project; with no project there is nothing to show, so it is an em dash. */
function selectedField(state: Loadable<SummaryData>, pick: (snapshot: ProjectSnapshot) => string): string {
  return valueText(state, (value) => (value.selected ? pick(value.selected) : '—'));
}

/** Two lines of assurance copy; only a recorded run carries accuracy figures. */
function accuracyLines(state: Loadable<SummaryData>): [string, string | null] {
  if (state.status === 'loading') return ['Reading the assurance run…', null];
  if (state.status === 'error') return ['The assurance run did not load, so no accuracy is shown.', null];
  const { accuracy, run_id: runId } = state.value.scoreboard;
  if (!accuracy) return ['No accuracy figure: no assurance run has been recorded.', null];
  const { false_positives: falsePositives, false_negatives: misses } = accuracy;
  return [
    `Assurance run ${runId ?? '—'}`,
    `Precision ${formatRate(accuracy.precision)}, recall ${formatRate(accuracy.recall)}, ` +
      `${falsePositives} false ${plural(falsePositives, 'positive')}, ${misses} ${plural(misses, 'miss', 'misses')}.`,
  ];
}

function summaryText(state: Loadable<SummaryData>): TextOverrides {
  const severity = (snapshot: ProjectSnapshot, tier: string) =>
    snapshot.findings.filter((finding) => finding.severity === tier).length;
  return {
    t9: selectedField(state, (snapshot) => `DASHBOARD   /   ${snapshot.project.code}`),
    t10: selectedField(state, (snapshot) => snapshot.project.code),
    t11: selectedField(state, (snapshot) => `Bid date ${snapshot.project.bid_date ?? 'not recorded'}`),
    t13: '—',
    t14: 'Not reported by the API',
    t16: selectedField(state, (snapshot) => String(snapshot.observations)),
    t17: selectedField(
      state,
      (snapshot) => `${severity(snapshot, 'CRITICAL')} critical  ·  ${severity(snapshot, 'MAJOR')} major`,
    ),
    t19: selectedField(state, (snapshot) => `${snapshot.reviewed} / ${snapshot.observations}`),
    t22: selectedField(
      state,
      (snapshot) => `${snapshot.observations} ${plural(snapshot.observations, 'observation')} raised for ${snapshot.project.code}.`,
    ),
    t23: selectedField(state, (snapshot) => `Decisions recorded for ${snapshot.reviewed} of ${snapshot.observations}.`),
    t24: <Link to="/dashboard">Back to dashboard</Link>,
    t25: selectedField(state, (snapshot) => `${snapshot.project.code}    /    SUMMARY    /    SHEET 29`),
  };
}

/** Route /summary?project=<id>: one project's summary; the first project when none is requested. */
export function ValleyApproachSummaryPage() {
  const [params] = useSearchParams();
  const requested = params.get('project');
  const state = useLoad(() => loadSummary(requested), [requested]);
  const selectedCode = (value: SummaryData) => value.selected?.project.code ?? value.projects[0]?.code ?? null;
  const [assurance, assuranceDetail] = accuracyLines(state);
  return (
    <ExtraScreen
      id="valley-summary"
      label="Valley approach summary"
      spec={valleySummary}
      header={headerFor(state, selectedCode)}
      text={summaryText(state)}
      banner={<StateBanner state={state} />}
    >
      <PreviewImage src={summaryCut} alt="Road cut between slopes beside a river" left={804} top={501} width={552} height={210} />
      <p className="extra-line" style={{ left: 89, top: 648 }}>
        {assurance}
      </p>
      {assuranceDetail && (
        <p className="extra-line" style={{ left: 89, top: 674 }}>
          {assuranceDetail}
        </p>
      )}
    </ExtraScreen>
  );
}
