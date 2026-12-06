import type { Loadable } from '../landing/template/serverState';
import type { TextOverrides } from '../landing/template/types';
import { loadIndex, useLoad, type ProjectIndex } from './data';
import { ExtraScreen, headerFor, linkOverrides, StateBanner, unavailable, valueText } from './shell';
import { blindFirst } from './template/screens/blind-first';

const NOT_RUN_REASON = 'Not run: this build has no blind-first data';
const BRIDGE_SPAN_LABELS = ['t26', 't27', 't28', 't29', 't30', 't31', 't32'];

/**
 * Tier B. contracts/openapi.yaml has no blind-first endpoint, so this screen always reports
 * "not run" and shows no reading, span count or conclusion.
 */
function blindFirstText(state: Loadable<ProjectIndex>): TextOverrides {
  const spanOverrides: TextOverrides = {};
  for (const id of BRIDGE_SPAN_LABELS) spanOverrides[id] = '—';
  return {
    t9: 'BLIND-FIRST REVIEW   /   NOT RUN',
    t10: 'Blind-first not run',
    t11: 'The API holds no blind-first data, so there is no source reading to record.',
    t20: 'SOURCE A   /   NOT RUN',
    t21: '—',
    t22: 'No reading recorded',
    t23: 'SOURCE B   /   NOT RUN',
    t24: '—',
    t25: 'No reading recorded',
    ...spanOverrides,
    t34: 'No reading is recorded, so no machine conclusion is revealed.',
    t35: unavailable('Save reading and reveal   →', NOT_RUN_REASON),
    t36: valueText(state, (value) => `${value.projects[0]?.code ?? 'NO PROJECT'}    /    BLIND-FIRST    /    SHEET 33`),
    ...linkOverrides([
      ['t5', 'Overview', '/summary'],
      ['t6', 'Package', '/intake'],
      ['t7', 'Observations', '/workbench'],
      ['t8', 'Chainage', '/spine'],
      ['t13', 'Assurance', '/accuracy'],
      ['t14', 'Reports', '/exports'],
      ['t18', 'Coverage', '/coverage'],
      ['t19', 'Rules', '/rules'],
    ]),
  };
}

/** Route /blind-first: Tier B screen, reported as not run until the API carries blind-first data. */
export function BlindFirstAssessmentPage() {
  const state = useLoad(loadIndex, []);
  return (
    <ExtraScreen
      id="blind-first"
      label="Blind-first assessment"
      spec={blindFirst}
      header={headerFor(state, (value) => value.projects[0]?.code ?? null)}
      text={blindFirstText(state)}
      banner={<StateBanner state={state} />}
    />
  );
}
