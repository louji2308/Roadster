import type { Loadable } from '../landing/template/serverState';
import type { TextOverrides } from '../landing/template/types';
import { loadIndex, useLoad, type ProjectIndex } from './data';
import { ExtraScreen, headerFor, linkOverrides, StateBanner, valueText } from './shell';
import { presenterControls } from './template/screens/presenter-controls';

const ACTS: Array<[string, string, string]> = [
  ['t13', 'Cover   →', '/'],
  ['t15', 'Dashboard   →', '/dashboard'],
  ['t17', 'New workspace   →', '/intake'],
  ['t19', 'Overview   →', '/summary'],
  ['t21', 'Observations   →', '/workbench'],
  ['t23', 'Chainage   →', '/spine'],
  ['t25', 'Assurance   →', '/accuracy'],
  ['t27', 'Rules   →', '/rules'],
  ['t29', 'Reports   →', '/exports'],
];

function presenterText(state: Loadable<ProjectIndex>): TextOverrides {
  return {
    t9: valueText(
      state,
      (value) => `PRESENTER   /   ${value.meta.mode === 'SYNTHETIC' ? 'SYNTHETIC REHEARSAL' : 'REVIEW WALKTHROUGH'}`,
      'PRESENTER   /   …',
      'PRESENTER   /   —',
    ),
    t11: 'Choose an act to jump to its screen. Replay the run from the intake.',
    ...linkOverrides(ACTS),
    ...linkOverrides([
      ['t30', 'Replay run   →', '/intake'],
      ['t31', 'Return to cover', '/'],
      ['t32', 'Preview empty state', '/dashboard/empty'],
    ]),
  };
}

/** Route /presenter: the walkthrough acts and the presenter shortcuts, all of them existing app routes. */
export function PresenterControlsPage() {
  const state = useLoad(loadIndex, []);
  return (
    <ExtraScreen
      id="presenter-controls"
      label="Presenter controls"
      spec={presenterControls}
      header={headerFor(state, (value) => value.projects[0]?.code ?? null)}
      text={presenterText(state)}
      banner={<StateBanner state={state} />}
    />
  );
}
