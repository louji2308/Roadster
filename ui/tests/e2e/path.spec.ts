import { expect, test } from '@playwright/test';
import type { CoverageResponse } from '../../src/api/types';
import {
  API_BASE,
  COMPLETE_COPY,
  buildPackage,
  confirmFileTypes,
  createWorkspace,
  projectIdFor,
} from './support';

const CODE = 'E2E-PATH-01';
const XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';

test('the officer path from identify to a persisted review and the exports', async ({ page }, testInfo) => {
  test.setTimeout(90_000);
  const zipPath = buildPackage(testInfo);
  const nav = page.getByRole('navigation', { name: 'Primary' });
  const intake = nav.getByRole('link', { name: 'Intake', exact: true });
  const workbench = nav.getByRole('link', { name: 'Workbench', exact: true });
  let servedIds: string[] = [];

  await test.step('identify the workspace', async () => {
    await createWorkspace(page, CODE);
  });

  await test.step('keep the selected package when leaving Intake, then upload it', async () => {
    await page.getByLabel('Choose the DPR package').setInputFiles(zipPath);
    await nav.getByRole('link', { name: 'Home', exact: true }).click();
    await intake.click();
    await expect(page.getByRole('heading', { name: /Add package$/ })).toBeVisible();
    await expect(page.getByText('generated-dpr.zip', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Continue' }).click();
    await expect(page.getByRole('heading', { name: /Review$/ })).toBeVisible();
  });

  await test.step('confirm the file types', async () => {
    await confirmFileTypes(page);
  });

  await test.step('keep the run screen across navigation and finish in the background', async () => {
    const confirm = page.getByLabel('I understand observations are for officer review.');
    await confirm.check();
    await workbench.click();
    await intake.click();
    await expect(confirm).toBeChecked();

    let releasePoll = () => {};
    const pollGate = new Promise<void>((resolve) => { releasePoll = resolve; });
    await page.route('**/api/jobs/*', async (route) => {
      await pollGate;
      await route.continue();
    });
    try {
      await page.getByRole('button', { name: 'Start reading' }).click();
      await workbench.click();
      await intake.click();
      await expect(page.getByRole('heading', { name: 'Processing DPR' })).toBeVisible();
      await expect(page.getByRole('button', { name: 'Start reading' })).toHaveCount(0);
      await workbench.click();
      const finished = page.waitForResponse(async (response) => (
        response.url().includes('/api/jobs/') && response.ok()
        && ['COMPLETED', 'FAILED'].includes((await response.json()).status)
      ));
      releasePoll();
      expect((await (await finished).json()).status).toBe('COMPLETED');
      await expect(page).toHaveURL(/\/workbench$/);

      await intake.click();
      await expect(page.getByText(COMPLETE_COPY)).toBeVisible();
      await page.getByRole('link', { name: 'View completed run' }).click();
      await intake.click();
      await expect(page.getByText(COMPLETE_COPY)).toBeVisible();
    } finally {
      releasePoll();
      await page.unroute('**/api/jobs/*');
    }
  });

  await test.step('keep same-numbered unread pages separate and handle an older overview API', async () => {
    const coverageRoute = '**/api/projects/*/coverage';
    const overviewRoute = '**/api/projects/*/overview';
    await page.route(coverageRoute, async (route) => {
      const response = await route.fetch();
      const coverage: CoverageResponse = await response.json();
      expect(coverage.documents?.length).toBeGreaterThanOrEqual(2);
      const documents = coverage.documents?.map((doc, index) => ({
        ...doc, unreadable_pages: index < 2 ? [1] : [],
      }));
      await route.fulfill({ response, json: { ...coverage, documents } });
    });
    await page.route(overviewRoute, (route) => route.fulfill({ status: 404, json: { detail: 'Not Found' } }));
    try {
      await page.goto('/workbench');
      await expect(page.getByText('2 unread pages', { exact: true })).toBeVisible();
      await expect(page.getByText(/2 pages need a manual read\.$/)).toBeVisible();
      await expect(page.getByText(/The detailed run breakdown requires a newer backend/)).toBeVisible();
      await expect(page.getByText('undefined: undefined', { exact: true })).toHaveCount(0);
    } finally {
      await page.unroute(coverageRoute);
      await page.unroute(overviewRoute);
    }
    await page.reload();
    await expect(page.getByRole('heading', { name: 'Run overview', exact: true })).toBeVisible();
    await intake.click();
  });

  await test.step('the tree has findings in at least two categories, each open and reachable once', async () => {
    await workbench.click();
    const branchesWithLeaves = page.locator('[data-branch]').filter({ has: page.locator('[data-finding-id]') });
    await expect.poll(() => branchesWithLeaves.count(), { timeout: 30_000 }).toBeGreaterThanOrEqual(2);

    const projectId = await projectIdFor(page, CODE);
    const served = (await (await page.request.get(`${API_BASE}/api/projects/${projectId}/findings`)).json()) as {
      items: { id: string }[];
    };
    servedIds = served.items.map((item) => item.id);
    expect(servedIds.length, 'the run serves findings').toBeGreaterThan(0);

    const branchCount = await branchesWithLeaves.count();
    for (let index = 0; index < branchCount; index += 1) {
      await expect(branchesWithLeaves.nth(index)).toHaveJSProperty('open', true);
    }

    const leafIds = await page.locator('[data-finding-id]').evaluateAll(
      (elements) => elements.map((element) => element.getAttribute('data-finding-id') ?? ''),
    );
    expect(new Set(leafIds).size, 'each finding appears once in the tree').toBe(leafIds.length);
    expect([...leafIds].sort(), 'every served finding is reachable in the tree').toEqual([...servedIds].sort());
  });

  const target = servedIds[0];
  const leafOf = (id: string) => page.locator(`[data-finding-id="${id}"]`);
  const branchOf = (id: string) => page.locator(`details[data-branch]:has([data-finding-id="${id}"])`);

  await test.step('a direct link opens its leaf', async () => {
    await page.goto(`/workbench?finding=${encodeURIComponent(target)}`);
    await expect(leafOf(target)).toHaveAttribute('aria-current', 'true');
    await expect(branchOf(target)).toHaveJSProperty('open', true);
    await expect(page.locator('#selected-finding').getByRole('heading', {
      name: new RegExp(`^Finding ${target.slice(0, 10).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`),
    })).toBeVisible();
  });

  await test.step('the selection and its branch survive a CONFIRMED review', async () => {
    await page.getByLabel('Officer', { exact: true }).fill('E2E Officer');
    await page.getByRole('button', { name: 'Confirm finding' }).click();
    await expect(page.getByRole('status').filter({ hasText: 'Saved: Confirmed' })).toBeVisible();
    expect(new URL(page.url()).searchParams.get('finding')).toBe(target);
    await expect(leafOf(target)).toHaveAttribute('aria-current', 'true');
    await expect(leafOf(target)).toContainText('Confirmed');
    await expect(branchOf(target)).toHaveJSProperty('open', true);
    await page.reload();
    await expect(page.locator('#selected-finding dl dt:text-is("Review status") + dd')).toHaveText('Confirmed');
  });

  await test.step('the list view still opens each finding', async () => {
    await page.goto('/workbench');
    await page.getByRole('button', { name: 'List view' }).click();
    await expect(page.getByRole('button', { name: 'List view' })).toHaveAttribute('aria-pressed', 'true');
    await page.getByRole('link', { name: /^Open finding / }).first().click();
    await expect(page).toHaveURL(/\/findings\//);
    await expect(page.locator('dl dt:text-is("Review status") + dd')).toBeVisible();
  });

  await test.step('export the letter and the workbook', async () => {
    await page.goto('/exports');
    await expect(page.getByRole('heading', { name: 'Reports and exports' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download letter (.pdf)' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download workbook (.xlsx)' })).toBeVisible();
    const projectId = await projectIdFor(page, CODE);
    const exports = [
      { kind: 'letter', type: 'application/pdf', magic: '%PDF-' },
      { kind: 'workbook', type: XLSX_TYPE, magic: 'PK' },
    ];
    for (const item of exports) {
      const response = await page.request.get(`${API_BASE}/api/projects/${projectId}/export?kind=${item.kind}`);
      expect(response.status(), `${item.kind} status`).toBe(200);
      expect(response.headers()['content-type'], `${item.kind} content type`).toContain(item.type);
      expect((await response.body()).subarray(0, item.magic.length).toString(), `${item.kind} file signature`).toBe(
        item.magic,
      );
    }
  });
});
