import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import type { Loadable } from '../landing/template/serverState';
import type { TextOverrides } from '../landing/template/types';
import { loadDashboard, loadIndex, pad2, useLoad, type DashboardData, type ProjectSnapshot } from './data';
import { ExtraScreen, headerFor, PreviewImage, StateBanner, unavailable, valueText, type HeaderInfo } from './shell';
import { emptyDashboard } from './template/screens/empty-dashboard';
import { workspaceDashboard } from './template/screens/workspace-dashboard';
import cardRoad from '../../assets/card-road.webp';
import cardDesign from '../../assets/card-design.webp';
import cardBridge from '../../assets/card-bridge.webp';

interface CardIds {
  header: string;
  code: string;
  bid: string;
  counts: string;
  action: string;
}

const CARD_ONE: CardIds = { header: 't30', code: 't31', bid: 't32', counts: 't40', action: 't41' };
const CARD_TWO: CardIds = { header: 't33', code: 't34', bid: 't35', counts: 't42', action: 't43' };
const PREVIEW_SLOTS = [
  { left: 64, src: cardRoad, alt: 'Highway curve through mountains' },
  { left: 508, src: cardDesign, alt: 'Drafting table with a chainage line on grid paper' },
  { left: 952, src: cardBridge, alt: 'Concrete bridge over a valley' },
];

function cardText(
  state: Loadable<DashboardData>,
  snapshot: ProjectSnapshot | undefined,
  number: number,
  ids: CardIds,
  action: { label: string; to: string },
): TextOverrides {
  const heading = `WORKSPACE ${pad2(number)}`;
  if (state.status !== 'ready') {
    const pending = state.status === 'loading' ? '…' : '—';
    return {
      [ids.header]: heading,
      [ids.code]: pending,
      [ids.bid]: pending,
      [ids.counts]: pending,
      [ids.action]: unavailable(action.label, 'Available once the workspace has loaded'),
    };
  }
  if (snapshot) {
    return {
      [ids.header]: heading,
      [ids.code]: snapshot.project.code,
      [ids.bid]: `Bid date ${snapshot.project.bid_date ?? 'not recorded'}`,
      [ids.counts]: `Status: ${snapshot.project.mode === 'SYNTHETIC' ? 'Synthetic' : 'Real'}`,
      [ids.action]: <Link to={action.to}>{action.label}</Link>,
    };
  }
  return {
    [ids.header]: heading,
    [ids.code]: 'No second workspace',
    [ids.bid]: 'Create one from the intake.',
    [ids.counts]: null,
    [ids.action]: <Link to="/intake">Create workspace   →</Link>,
  };
}

function workspaceText(state: Loadable<DashboardData>): TextOverrides {
  const ready = state.status === 'ready' ? state.value : null;
  const snapshots = ready?.snapshots ?? [];
  /** Every project id returns the same repo-wide run, so its totals are shown once, not summed per project. */
  const run = snapshots[0];
  let countLabel = 'Projects';
  if (ready) {
    const kind = ready.meta.mode === 'SYNTHETIC' ? 'Synthetic' : 'Real';
    countLabel = ready.projects.length > 2 ? `Showing the first two of ${ready.projects.length}` : `${kind} projects`;
  }
  return {
    t19: valueText(state, (value) => pad2(value.projects.length)),
    t20: countLabel,
    t22: '—',
    t23: 'Not reported by the API',
    t25: valueText(state, () => (run ? String(run.observations) : '—')),
    t26: 'Raised in the shared run',
    t28: valueText(state, () => (run ? `${run.reviewed} / ${run.observations}` : '—')),
    t29: 'One shared run covers all projects',
    ...cardText(state, snapshots[0], 1, CARD_ONE, { label: 'Open workspace   →', to: '/workbench' }),
    ...cardText(state, snapshots[1], 2, CARD_TWO, {
      label: 'View project summary',
      to: `/summary?project=${encodeURIComponent(snapshots[1]?.project.id ?? '')}`,
    }),
    t44: <Link to="/intake">Create workspace   +</Link>,
  };
}

function emptyText(): TextOverrides {
  return {
    t15: <Link to="/intake">Create workspace   →</Link>,
    t16: <Link to="/intake">Load demo workspaces</Link>,
  };
}

function EmptyView({ header, banner }: { header: HeaderInfo; banner: ReactNode }) {
  return (
    <ExtraScreen
      id="empty-dashboard"
      label="Empty dashboard"
      spec={emptyDashboard}
      header={header}
      text={emptyText()}
      banner={banner}
    />
  );
}

/** Route /dashboard: the project index, or the empty template when the API holds no projects. */
export function WorkspaceDashboardPage() {
  const state = useLoad(loadDashboard, []);
  if (state.status === 'ready' && state.value.projects.length === 0) {
    return <EmptyView header={headerFor(state, () => null)} banner={<StateBanner state={state} />} />;
  }
  return (
    <ExtraScreen
      id="workspace-dashboard"
      label="Workspace dashboard"
      spec={workspaceDashboard}
      header={headerFor(state, (value) => value.projects[0]?.code ?? null)}
      text={workspaceText(state)}
      banner={<StateBanner state={state} />}
    >
      {PREVIEW_SLOTS.map((slot) => (
        <PreviewImage key={slot.left} src={slot.src} alt={slot.alt} left={slot.left} top={500} width={424} height={128} />
      ))}
    </ExtraScreen>
  );
}

/** Route /dashboard/empty: the empty-state template, shown for a project-less API or as a preview. */
export function EmptyDashboardPage() {
  const state = useLoad(loadIndex, []);
  return (
    <EmptyView
      header={headerFor(state, (value) => value.projects[0]?.code ?? null)}
      banner={<StateBanner state={state} />}
    />
  );
}
