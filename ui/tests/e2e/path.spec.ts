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
  let boqIds: string[] = [];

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
      items: { id: string; rule_id: string }[];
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

    // The two generated inputs fill two different branches: the report's length (chainage) and the cost workbook's row.
    const populated = await branchesWithLeaves.evaluateAll(
      (elements) => elements.map((element) => element.getAttribute('data-branch') ?? ''),
    );
    expect(populated, 'the chainage branch and the cost branch both hold findings').toEqual(
      expect.arrayContaining(['chainage', 'quantities']),
    );

    boqIds = served.items.filter((item) => item.rule_id === 'ARITH-TOTAL').map((item) => item.id);
    expect(boqIds, 'the cost workbook row 2 x 5 recorded as 12 serves one BOQ line-amount finding').toHaveLength(1);
    const cost = page.locator('details[data-branch="quantities"]');
    await expect(cost).toHaveCount(1);
    await expect(cost.getByText('Quantities, costs, and workbooks', { exact: true })).toBeVisible();
    await expect(cost).toHaveJSProperty('open', true);
    await expect(cost.locator('[data-finding-id]'), 'the cost branch holds the BOQ finding and nothing else').toHaveCount(1);
    await expect(cost.locator(`[data-finding-id="${boqIds[0]}"]`)).toHaveCount(1);
    await expect(page.locator(`[data-finding-id="${boqIds[0]}"]`), 'the BOQ finding is reachable exactly once').toHaveCount(1);
    await expect(cost.locator('details[data-family="ARITH-TOTAL"]')).toHaveCount(1);
  });

  await test.step('the BOQ finding opens with its calculation and three labelled operands', async () => {
    await page.goto(`/workbench?finding=${encodeURIComponent(boqIds[0])}`);
    await expect(page.locator(`[data-finding-id="${boqIds[0]}"]`)).toHaveAttribute('aria-current', 'true');
    const calculation = page.locator('#selected-finding .rb-calc');
    await expect(calculation.getByRole('heading', { name: 'Calculation' })).toBeVisible();
    await expect(calculation.locator('.rb-calc__statement')).toContainText('stated amount 12');
    await expect(calculation.locator('.rb-calc__statement')).toContainText('calculated amount 10.00 = quantity 2 x rate 5');
    const operands = calculation.locator('.rb-calc__operand');
    await expect(operands).toHaveCount(3);
    await expect(operands.nth(0)).toContainText('Operand 1 · Stated amount');
    await expect(operands.nth(0)).toContainText('Extracted: 12');
    await expect(operands.nth(1)).toContainText('Operand 2 · Quantity');
    await expect(operands.nth(1)).toContainText('Extracted: 2');
    await expect(operands.nth(2)).toContainText('Operand 3 · Rate');
    await expect(operands.nth(2)).toContainText('Extracted: 5');
    // Each evidence card carries its own role label, never "Source B" twice, and no raw claim key is shown.
    const captions = page.locator('#selected-finding .rb-evidence__figure figcaption strong');
    await expect(captions).toHaveText(['Stated amount', 'Quantity', 'Rate']);
    await expect(page.locator('#selected-finding')).not.toContainText('local:');
    await expect(page.locator('.ftree')).not.toContainText('local:');
  });

  await test.step('the derived-length finding draws one box per value', async () => {
    const projectId = await projectIdFor(page, CODE);
    const spine = (await (await page.request.get(`${API_BASE}/api/projects/${projectId}/chainage-spine?finding_claims_only=true`)).json()) as {
      claims: { id: string; attribute: string; anchor: { location: { bbox?: number[] } } }[];
    };
    const boxes = spine.claims
      .filter((claim) => ['length_km', 'start_m', 'end_m'].includes(claim.attribute))
      .map((claim) => JSON.stringify(claim.anchor.location.bbox));
    expect(boxes).toHaveLength(3);
    expect(new Set(boxes).size, 'the stated length and both limits have different boxes').toBe(3);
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

  await test.step('a review without an officer name is refused visibly, then the Workbench nav stays current', async () => {
    await page.goto(`/findings/${encodeURIComponent(boqIds[0])}`);
    await expect(page).toHaveTitle(/^Finding .* · Roadster$/);
    await expect(workbench).toHaveAttribute('aria-current', 'page');
    await expect(page.locator('main')).toHaveCount(1);
    await page.locator('input[aria-invalid], label:has-text("Officer") input').first().fill('');
    await page.getByRole('button', { name: 'Not useful' }).click();
    await expect(page.getByTestId('review-refusal')).toContainText('Choose a reason');
    await expect(page.locator('select')).toBeFocused();
    await page.getByRole('button', { name: 'Resolved' }).click();
    await expect(page.getByTestId('review-refusal')).toContainText('Enter the officer name');
    await expect(page.getByLabel('Officer', { exact: true })).toBeFocused();
  });

  await test.step('the list view still opens each finding', async () => {
    await page.goto('/workbench');
    await page.getByRole('button', { name: 'List view' }).click();
    await expect(page.getByRole('button', { name: 'List view' })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.getByRole('link', { name: /^Open finding \S+ ARITH-TOTAL$/ }), 'the list shows the BOQ finding once').toHaveCount(1);
    await expect(page.getByRole('link', { name: /^Open finding / })).toHaveCount(servedIds.length);
    await page.getByRole('link', { name: /^Open finding / }).first().click();
    await expect(page).toHaveURL(/\/findings\//);
    await expect(page.locator('dl dt:text-is("Review status") + dd')).toBeVisible();
  });

  await test.step('compare identified structures across the source documents', async () => {
    await nav.getByRole('link', { name: 'Matrix', exact: true }).click();
    await expect(page.getByRole('heading', { name: 'Structure comparison' })).toBeVisible();
    const match = page.getByRole('row', { name: /BR-02/ });
    await expect(match.getByRole('rowheader')).toHaveText(/BR-02\s*Matched/);
    await expect(match.getByRole('cell', { name: 'Km 0+500', exact: true })).toBeVisible();
    await expect(match.getByRole('cell').filter({ hasText: /span_m: 12/ })).toHaveCount(2);

    const singleSource = page.getByRole('row', { name: /BR-03/ });
    await expect(singleSource.getByRole('rowheader')).toHaveText(/BR-03\s*Single source/);
    await expect(singleSource.getByRole('cell', { name: 'not reported', exact: true })).toBeVisible();
    await expect(page.getByRole('rowheader', { name: /^local:/ })).toHaveCount(0);
    await page.getByRole('button', { name: /^Rows with a not-reported cell/ }).click();
    await expect(singleSource).toBeVisible();
    await expect(match).toHaveCount(0);
  });

  await test.step('export the dashboard, letter and workbook', async () => {
    await page.goto('/exports');
    await expect(page.getByRole('heading', { name: 'Reports and exports' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download letter (.pdf)' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download workbook (.xlsx)' })).toBeVisible();
    await page.goto('/exports/letter');
    await expect(page.getByRole('heading', { name: 'Draft review letter' })).toBeVisible();
    await expect(page.locator('iframe.exports-preview')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole('button', { name: 'Download letter (.pdf)' })).toBeVisible();
    await page.goto('/exports/workbook');
    await expect(page.getByRole('heading', { name: 'Review workbook' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download workbook (.xlsx)' })).toBeVisible();
    await page.goto('/exports');
    const dashboardDownload = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download dashboard (.pdf)' }).click();
    expect((await dashboardDownload).suggestedFilename()).toBe(`${CODE}-dashboard.pdf`);
    const projectId = await projectIdFor(page, CODE);
    const exports = [
      { kind: 'letter', type: 'application/pdf', magic: '%PDF-' },
      { kind: 'workbook', type: XLSX_TYPE, magic: 'PK' },
      { kind: 'dashboard', type: 'application/pdf', magic: '%PDF-' },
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

  await test.step('New workspace opens a blank Identify form, not the open workspace', async () => {
    await nav.getByRole('link', { name: 'Home', exact: true }).click();
    await page.getByRole('link', { name: 'New workspace' }).click();
    await expect(page.getByRole('heading', { name: /Identify$/ })).toBeVisible();
    await expect(page.getByLabel('Project code')).toHaveValue('');
    await expect(page.getByLabel('Design chainage')).toHaveValue('');
    await page.getByLabel('Design chainage').fill('5+000 to 0+000');
    await expect(page.getByRole('alert')).toContainText('runs backwards');
    await expect(page.getByRole('button', { name: 'Continue' })).toBeDisabled();
  });
});
