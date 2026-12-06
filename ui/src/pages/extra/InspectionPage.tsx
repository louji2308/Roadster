import { useSearchParams } from 'react-router-dom';
import type { Loadable } from '../landing/template/serverState';
import type { TextOverrides } from '../landing/template/types';
import { formatPageRanges, loadInspection, unreadablePages, useLoad, type InspectionData } from './data';
import { ExtraScreen, headerFor, linkOverrides, StateBanner, valueText } from './shell';
import { manualInspection } from './template/screens/manual-inspection';

interface Copy {
  heading: string;
  subtitle: string;
  pageLabel: string;
  count: string;
  detail: string;
  rules: string | null;
}

function waitingRuleTitles(value: InspectionData): string[] {
  const titles = new Map(value.rules.map((rule) => [rule.id, rule.title]));
  return (value.selected?.coverage ?? [])
    .filter((record) => (record.unreadable_pages ?? []).length > 0)
    .map((record) => titles.get(record.rule_id) ?? record.rule_id);
}

function copyFor(state: Loadable<InspectionData>): Copy {
  if (state.status === 'loading') {
    return {
      heading: 'Checking coverage',
      subtitle: 'Reading the coverage record.',
      pageLabel: 'COVERAGE   /   …',
      count: '…',
      detail: 'Reading the coverage record…',
      rules: null,
    };
  }
  if (state.status === 'error') {
    return {
      heading: 'Coverage did not load',
      subtitle: 'No page status is shown until the coverage record loads.',
      pageLabel: 'COVERAGE   /   —',
      count: '—',
      detail: 'The coverage record did not load, so no page status is shown.',
      rules: null,
    };
  }
  const pages = [...new Set(unreadablePages(state.value.selected?.coverage ?? []))];
  if (pages.length === 0) {
    return {
      heading: 'No manual inspection needed',
      subtitle: 'No page in the coverage record needs manual inspection.',
      pageLabel: 'NO UNREADABLE PAGES',
      count: 'No unreadable pages',
      detail: 'The coverage record lists no unreadable page for this workspace.',
      rules: null,
    };
  }
  const waiting = waitingRuleTitles(state.value);
  return {
    heading: 'Manual inspection required',
    subtitle: 'These pages could not support an automated conclusion.',
    pageLabel: `UNREADABLE PAGES   /   ${formatPageRanges(pages)}`,
    count: `${pages.length} unreadable page${pages.length === 1 ? '' : 's'}`,
    detail: 'These pages were not read automatically. No observation was inferred from them.',
    rules: waiting.length ? `Rules waiting on these pages: ${waiting.join(', ')}` : null,
  };
}

function inspectionText(state: Loadable<InspectionData>): TextOverrides {
  const selected = state.status === 'ready' ? state.value.selected : null;
  const copy = copyFor(state);
  const overview = selected ? `/summary?project=${encodeURIComponent(selected.project.id)}` : '/summary';
  return {
    t10: copy.heading,
    t11: copy.subtitle,
    t20: copy.pageLabel,
    t21: copy.count,
    t22: copy.detail,
    t23: copy.rules === null ? null : <span className="extra-wrap">{copy.rules}</span>,
    t25: valueText(state, (value) => `${value.selected?.project.code ?? 'NO PROJECT'}    /    INSPECTION    /    SHEET 31`),
    ...linkOverrides([
      ['t5', 'Overview', overview],
      ['t6', 'Package', '/intake'],
      ['t7', 'Observations', '/workbench'],
      ['t8', 'Chainage', '/spine'],
      ['t13', 'Assurance', '/accuracy'],
      ['t14', 'Reports', '/exports'],
      ['t18', 'Coverage', '/coverage'],
      ['t19', 'Rules', '/rules'],
      ['t24', 'Back to coverage', '/coverage'],
    ]),
  };
}

/** Route /inspection?project=<id>: the pages coverage could not read, for manual inspection. */
export function ManualInspectionPage() {
  const [params] = useSearchParams();
  const requested = params.get('project');
  const state = useLoad(() => loadInspection(requested), [requested]);
  return (
    <ExtraScreen
      id="manual-inspection"
      label="Manual inspection"
      spec={manualInspection}
      header={headerFor(state, (value) => value.selected?.project.code ?? value.projects[0]?.code ?? null)}
      text={inspectionText(state)}
      banner={<StateBanner state={state} />}
    />
  );
}
