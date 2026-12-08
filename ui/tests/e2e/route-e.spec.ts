import { expect, test, type Page, type Route } from '@playwright/test';

const project = { id: 'route-e-project', code: 'ROUTE-E', mode: 'SYNTHETIC', bid_date: null, chainage_limits_m: null };
const anchor = (page: number) => ({
  doc_id: 'DOC-A',
  revision: '02',
  location: { page, bbox: [0, 0, 1, 1] },
  extractor: 'test',
  confidence: 1,
});
const finding = {
  id: 'ROUTE-E-F1',
  rule_id: 'ROUTE-E-R1',
  family: 'bridge_span_count',
  verdict: 'NON_COMPLIANT',
  severity: 'MAJOR',
  confidence: 0.9,
  evidence_pair: [anchor(8), anchor(26)],
  values: [],
  governing_source: null,
  provision_ref: null,
  suggested_action: 'Reconcile the inventory.',
  refutations: [],
  model_stamp: { rule_version: 'test', engine_version: 'test', model_version: null },
  observation_text: 'Schedule B lists three spans; the design report lists four.',
  mode: 'SYNTHETIC',
};

async function mockApi(page: Page, options: { projects?: unknown[]; findings?: unknown[]; projectsStatus?: number } = {}) {
  await page.route('**/api/meta', (route: Route) =>
    route.fulfill({ json: { contract_version: '1.0.0', mode: 'SYNTHETIC' } }),
  );
  await page.route('**/api/projects', (route: Route) =>
    route.fulfill({
      status: options.projectsStatus ?? 200,
      json: options.projectsStatus ? { code: 'INTERNAL', message: 'down', detail: null } : { items: options.projects ?? [project], mode: 'SYNTHETIC' },
    }),
  );
  await page.route(`**/api/projects/${project.id}/findings**`, (route: Route) =>
    route.fulfill({ json: { items: options.findings ?? [finding], total: (options.findings ?? [finding]).length, mode: 'SYNTHETIC' } }),
  );
}

test('reports page shows the template copy, the review notice and the server observation', async ({ page }) => {
  await mockApi(page);
  await page.goto('/exports');
  await expect(page.getByText('Prepare the review package')).toBeVisible();
  await expect(page.getByText('MACHINE-GENERATED — FOR OFFICER REVIEW').first()).toBeVisible();
  await expect(page.getByText("1 observation from this workspace's run")).toBeVisible();
  await expect(page.getByText('Schedule B lists three spans; the design report lists four.')).toBeVisible();
});

test('export buttons save the file the contract endpoint returns, and show the API error when it refuses', async ({ page }) => {
  await mockApi(page);
  await page.route(/\/api\/projects\/route-e-project\/export\?kind=workbook$/, (route: Route) =>
    route.fulfill({
      status: 200,
      headers: {
        'access-control-allow-origin': '*',
        'access-control-expose-headers': 'Content-Disposition',
        'content-disposition': 'attachment; filename="route-e-workbook.xlsx"',
        'content-type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      },
      body: Buffer.from('PK\u0003\u0004', 'latin1'),
    }),
  );
  await page.route(/\/api\/projects\/route-e-project\/export\?kind=letter$/, (route: Route) =>
    route.fulfill({
      status: 409,
      headers: { 'access-control-allow-origin': '*' },
      json: { code: 'NOT_RUN', message: 'the workspace has no run yet', detail: null },
    }),
  );
  await page.goto('/exports');

  const workbook = page.waitForEvent('download');
  await page.getByLabel('Download workbook (.xlsx)').click();
  expect((await workbook).suggestedFilename()).toBe('route-e-workbook.xlsx');

  await page.getByLabel('Download letter (.pdf)').click();
  await expect(page.getByText('NOT_RUN: the workspace has no run yet')).toBeVisible();
});

test('draft letter and workbook preview render the confirmed observation from the server', async ({ page }) => {
  await mockApi(page);
  await page.goto('/exports/letter');
  await expect(page.getByText('Draft letter', { exact: true })).toBeVisible();
  await expect(page.getByText('Observation 01 · Bridge span count')).toBeVisible();
  await page.goto('/exports/workbook');
  await expect(page.getByText('Workbook preview', { exact: true })).toBeVisible();
  await expect(page.getByText('ROUTE-E-F1')).toBeVisible();
});

test('empty project list shows the empty state', async ({ page }) => {
  await mockApi(page, { projects: [] });
  await page.goto('/exports');
  await expect(page.getByText('No projects available')).toBeVisible();
});

test('server failure shows the error state', async ({ page }) => {
  await mockApi(page, { projectsStatus: 500 });
  await page.goto('/exports');
  await expect(page.getByText('The export preview did not load')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Try again' })).toBeVisible();
});
