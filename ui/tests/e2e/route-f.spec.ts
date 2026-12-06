import { expect, test, type Page, type Route } from '@playwright/test';

// Mounts the extra screens through the dev harness unless ROUTE_F_APP=1 (App.tsx routes).
const USE_APP_ROUTES = process.env.ROUTE_F_APP === '1';
const MACHINE_LINE = 'MACHINE-GENERATED — FOR OFFICER REVIEW';
const CORS = { 'Access-Control-Allow-Origin': '*' };

const projectA = { id: 'route-f-a', code: 'ROUTE-F-A', mode: 'SYNTHETIC', bid_date: '2026-02-12', chainage_limits_m: null };
const projectB = { id: 'route-f-b', code: 'ROUTE-F-B', mode: 'SYNTHETIC', bid_date: null, chainage_limits_m: null };

const anchor = { doc_id: 'DOC-F', revision: '02', location: { page: 1, bbox: [0, 0, 1, 1] }, extractor: 'test', confidence: 1 };
const finding = (id: string, severity: string) => ({
  id,
  rule_id: 'ROUTE-F-R1',
  family: 'bridge_span_count',
  verdict: 'NON_COMPLIANT',
  severity,
  confidence: 0.9,
  evidence_pair: [anchor, anchor],
  values: [],
  governing_source: null,
  provision_ref: null,
  suggested_action: 'Reconcile the inventory.',
  refutations: [],
  model_stamp: { rule_version: 'test', engine_version: 'test', model_version: null },
  observation_text: 'Route F observation.',
  mode: 'SYNTHETIC',
});

const findingsByProject: Record<string, unknown[]> = {
  [projectA.id]: [
    finding('ROUTE-F-A1', 'CRITICAL'),
    finding('ROUTE-F-A2', 'MAJOR'),
    finding('ROUTE-F-A3', 'MAJOR'),
    finding('ROUTE-F-A4', 'MINOR'),
    finding('ROUTE-F-A5', 'MINOR'),
  ],
  [projectB.id]: [finding('ROUTE-F-B1', 'MAJOR'), finding('ROUTE-F-B2', 'ADVISORY')],
};

const coverageByProject: Record<string, unknown[]> = {
  [projectA.id]: [
    { rule_id: 'ROUTE-F-R1', eligible: 4, checked: 4, unassessed: 0, reviewed: 2, unreadable_pages: [44, 45] },
    { rule_id: 'ROUTE-F-R2', eligible: 3, checked: 2, unassessed: 1, reviewed: 1, unreadable_pages: [45, 47] },
  ],
  [projectB.id]: [{ rule_id: 'ROUTE-F-R1', eligible: 2, checked: 2, unassessed: 0, reviewed: 1, unreadable_pages: [] }],
};

const rules = [
  { id: 'ROUTE-F-R1', title: 'Route F span count', parameter: 'span_count', provision_ids: [], provenance: 'A', status: 'ACTIVE', owner: null },
  { id: 'ROUTE-F-R2', title: 'Route F chainage', parameter: 'chainage', provision_ids: [], provenance: 'B', status: 'ACTIVE', owner: null },
];

const scoreboard = {
  mode: 'SYNTHETIC',
  run_id: 'ROUTE-F-RUN',
  accuracy: { sample_size: 10, precision: 0.8, recall: 0.5, false_positives: 1, false_negatives: 2 },
  coverage: [],
};

interface Fixture {
  mode?: 'SYNTHETIC' | 'REAL';
  projects?: unknown[];
  projectsStatus?: number;
}

function projectIdOf(route: Route): string {
  return new URL(route.request().url()).pathname.split('/')[3] ?? '';
}

async function mockApi(page: Page, options: Fixture = {}) {
  const mode = options.mode ?? 'SYNTHETIC';
  const projects = options.projects ?? [projectA, projectB];
  await page.route('**/api/meta', (route) => route.fulfill({ headers: CORS, json: { contract_version: '1.0.0', mode } }));
  await page.route('**/api/projects', (route) =>
    options.projectsStatus
      ? route.fulfill({
          status: options.projectsStatus,
          headers: CORS,
          json: { code: 'INTERNAL', message: 'Projects are unavailable', detail: null },
        })
      : route.fulfill({ headers: CORS, json: { items: projects, mode } }),
  );
  await page.route('**/api/projects/*/findings**', (route) => {
    const items = findingsByProject[projectIdOf(route)] ?? [];
    return route.fulfill({ headers: CORS, json: { items, total: items.length, mode } });
  });
  await page.route('**/api/projects/*/coverage', (route) =>
    route.fulfill({ headers: CORS, json: { mode, records: coverageByProject[projectIdOf(route)] ?? [] } }),
  );
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ headers: CORS, json: scoreboard }));
  await page.route('**/api/rules', (route) => route.fulfill({ headers: CORS, json: { items: rules, mode } }));
}

function open(page: Page, route: string) {
  return page.goto(USE_APP_ROUTES ? route : `/src/pages/extra/harness/index.html?route=${encodeURIComponent(route)}`);
}

test('workspace dashboard renders the projects, counts and observations from the API', async ({ page }) => {
  await mockApi(page);
  await open(page, '/dashboard');
  const screen = page.getByRole('region', { name: 'Workspace dashboard' });
  await expect(screen).toBeVisible();
  await expect(screen.getByText(MACHINE_LINE).first()).toBeVisible();
  await expect(screen.locator('.watermark[data-mode="SYNTHETIC"]').first()).toBeAttached();
  await expect(screen.getByText('02', { exact: true })).toBeVisible();
  await expect(screen.getByText('Synthetic projects', { exact: true })).toBeVisible();
  await expect(screen.getByText('Raised in the shared run')).toBeVisible();
  await expect(screen.getByText('One shared run covers all projects')).toBeVisible();
  await expect(screen.getByText('3 / 5', { exact: true })).toBeVisible();
  await expect(screen.getByText('ROUTE-F-A', { exact: true }).first()).toBeVisible();
  await expect(screen.getByText('ROUTE-F-B', { exact: true }).first()).toBeVisible();
  await expect(screen.getByText('Status: Synthetic')).toHaveCount(2);
  await expect(screen.getByText(/observations ·/)).toHaveCount(0);
  await expect(screen.getByText('Bid date 2026-02-12')).toBeVisible();
  await expect(screen.getByText('Bid date not recorded')).toBeVisible();
  await expect(screen.locator('img.extra-preview')).toHaveCount(3);
  await expect(screen.getByRole('img', { name: 'Concrete bridge over a valley' })).toBeVisible();
  await expect(screen.getByText('Eastbank corridor')).toHaveCount(0);
  await expect(page.locator('.watermark')).toHaveText('SYNTHETIC');
});

test('real-mode dashboard labels the data as real and does not watermark it', async ({ page }) => {
  await mockApi(page, { mode: 'REAL' });
  await open(page, '/dashboard');
  const screen = page.getByRole('region', { name: 'Workspace dashboard' });
  await expect(screen.getByText('REAL DATA').first()).toBeVisible();
  await expect(screen.getByText('Real projects', { exact: true })).toBeVisible();
  await expect(page.locator('.watermark')).toHaveCount(0);
});

test('empty dashboard shows the empty template when the API has no projects', async ({ page }) => {
  await mockApi(page, { projects: [] });
  await open(page, '/dashboard');
  const screen = page.getByRole('region', { name: 'Empty dashboard' });
  await expect(screen.getByText('No drawings on the table yet')).toBeVisible();
  await expect(screen.getByText('DASHBOARD / NO WORKSPACES')).toBeVisible();
  await expect(screen.getByText('No project yet').first()).toBeVisible();
  await expect(page.getByRole('region', { name: 'Workspace dashboard' })).toHaveCount(0);
});

test('/dashboard/empty renders the empty template for a populated API', async ({ page }) => {
  await mockApi(page);
  await open(page, '/dashboard/empty');
  const screen = page.getByRole('region', { name: 'Empty dashboard' });
  await expect(screen.getByText('No drawings on the table yet')).toBeVisible();
  await expect(screen.getByText('ROUTE-F-A', { exact: true }).first()).toBeVisible();
});

test('dashboard shows the error state, not the empty copy, when the projects request fails', async ({ page }) => {
  await mockApi(page, { projectsStatus: 500 });
  await open(page, '/dashboard');
  await expect(page.getByText('Workspace data did not load')).toBeVisible();
  await expect(page.getByText('MODE UNAVAILABLE').first()).toBeVisible();
  await expect(page.getByText('No drawings on the table yet')).toHaveCount(0);
  await expect(page.getByRole('region', { name: 'Workspace dashboard' }).getByText('—').first()).toBeVisible();
});

test('presenter controls link the acts to the app screens and show the mode', async ({ page }) => {
  await mockApi(page);
  await open(page, '/presenter');
  const screen = page.getByRole('region', { name: 'Presenter controls' });
  await expect(screen.getByText('PRESENTER / SYNTHETIC REHEARSAL')).toBeVisible();
  await expect(screen.getByText('Eight-minute walkthrough')).toBeVisible();
  await expect(screen.locator('a[href="/dashboard"]')).toHaveCount(2);
  await expect(screen.locator('a[href="/intake"]')).toHaveCount(2);
  await expect(screen.locator('a[href="/dashboard/empty"]')).toHaveCount(1);
  await expect(screen.locator('a[href="/exports"]')).toHaveCount(1);
  await expect(page.locator('.watermark')).toHaveText('SYNTHETIC');
});

test('valley summary shows the selected project, its counts and the recorded assurance run', async ({ page }) => {
  await mockApi(page);
  await open(page, '/summary?project=route-f-b');
  const screen = page.getByRole('region', { name: 'Valley approach summary' });
  await expect(screen.getByText('ROUTE-F-B', { exact: true }).first()).toBeVisible();
  await expect(screen.getByText('DASHBOARD / ROUTE-F-B')).toBeVisible();
  await expect(screen.getByText('2 observations raised for ROUTE-F-B.')).toBeVisible();
  await expect(screen.getByText('Decisions recorded for 1 of 2.')).toBeVisible();
  await expect(screen.getByText('1 / 2', { exact: true })).toBeVisible();
  await expect(screen.getByText('Bid date not recorded')).toBeVisible();
  await expect(screen.getByText('Assurance run ROUTE-F-RUN')).toBeVisible();
  await expect(screen.getByText('Precision 80.0%, recall 50.0%, 1 false positive, 2 misses.')).toBeVisible();
  await expect(screen.locator('img.extra-preview')).toHaveCount(1);
  await expect(screen.getByRole('img', { name: 'Road cut between slopes beside a river' })).toBeVisible();
  await expect(screen.getByText('Valley approach', { exact: true })).toHaveCount(0);
});

test('manual inspection lists the unreadable pages and the rules waiting on them', async ({ page }) => {
  await mockApi(page);
  await open(page, '/inspection?project=route-f-a');
  const screen = page.getByRole('region', { name: 'Manual inspection' });
  await expect(screen.getByText('Manual inspection required')).toBeVisible();
  await expect(screen.getByText('UNREADABLE PAGES / 44–45, 47')).toBeVisible();
  await expect(screen.getByText('3 unreadable pages', { exact: true })).toBeVisible();
  await expect(screen.getByText('Rules waiting on these pages: Route F span count, Route F chainage')).toBeVisible();
  await expect(screen.getByText('Scanned text is illegible')).toHaveCount(0);
});

test('blind-first assessment reports not run because the API has no blind-first data', async ({ page }) => {
  await mockApi(page);
  await open(page, '/blind-first');
  const screen = page.getByRole('region', { name: 'Blind-first assessment' });
  await expect(screen.getByText('Blind-first not run')).toBeVisible();
  await expect(screen.getByText('BLIND-FIRST REVIEW / NOT RUN')).toBeVisible();
  await expect(screen.getByText('3 spans', { exact: true })).toHaveCount(0);
  await expect(screen.locator('[aria-disabled="true"]', { hasText: 'Save reading and reveal' })).toBeVisible();
});
