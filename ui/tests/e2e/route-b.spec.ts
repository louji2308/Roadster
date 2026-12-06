import { expect, test } from '@playwright/test';

const API = `http://127.0.0.1:${process.env.ROADSTER_E2E_API_PORT ?? '18765'}`;
const MACHINE_BAND = 'MACHINE-GENERATED \u2014 FOR OFFICER REVIEW';
const REVIEW_PATHS = ['CONFIRMED', 'NOT_USEFUL', 'RESOLVED', 'FOLLOW_UP'];

type Request = import('@playwright/test').APIRequestContext;

async function projectId(request: Request): Promise<string> {
  const projects = await (await request.get(`${API}/api/projects`)).json();
  return projects.items[0].id as string;
}

async function reviewedIds(request: Request, status: string): Promise<string[]> {
  const list = await (await request.get(`${API}/api/projects/${await projectId(request)}/findings?status=${status}`)).json();
  return list.items.map((item: { id: string }) => item.id);
}

async function unreviewedFindingId(request: Request): Promise<string> {
  const reviewed = new Set((await Promise.all(REVIEW_PATHS.map((status) => reviewedIds(request, status)))).flat());
  const all = await (await request.get(`${API}/api/projects/${await projectId(request)}/findings`)).json();
  const verdicts = ['CONFLICT', 'NON_COMPLIANT', 'AUTHORITY_CONFLICT', 'LEGITIMATE_DIFFERENCE'];
  const open = all.items.find((item: { id: string; verdict: string }) => !reviewed.has(item.id) && verdicts.includes(item.verdict))
    ?? all.items.find((item: { id: string }) => !reviewed.has(item.id));
  if (!open) throw new Error('No unreviewed finding left in the API for the review test');
  return open.id as string;
}

test('an unavailable API is reported rather than replaced with fixture findings', async ({ page }) => {
  await page.route('**/api/projects', (route) => route.fulfill({
    status: 503,
    contentType: 'application/json',
    body: JSON.stringify({ code: 'UNAVAILABLE', message: 'Service unavailable' }),
  }));
  await page.goto('/workbench');
  await expect(page.getByRole('alert')).toContainText('Service unavailable');
  await expect(page.getByText('Showing synthetic fixtures')).toHaveCount(0);
});

test('the register renders API findings with the machine-generated band', async ({ page }) => {
  await page.goto('/workbench');
  await expect(page.getByRole('region', { name: 'Observation register' })).toBeVisible();
  const rows = page.locator('ol[aria-label="Findings"] > li');
  await expect(rows.first()).toBeVisible();
  expect(await rows.count()).toBeGreaterThan(0);
  expect(await rows.count()).toBeLessThanOrEqual(5);
  await expect(page.getByText(MACHINE_BAND).first()).toBeVisible();
  await expect(page.getByText('Showing synthetic fixtures')).toHaveCount(0);
});

test('a confirmed review persists after reload', async ({ page, request }) => {
  const id = await unreviewedFindingId(request);
  await page.goto(`/findings/${encodeURIComponent(id)}`);
  await expect(page.getByRole('region', { name: /Span count review|Difference explained|Authority conflict/ })).toBeVisible();
  await page.getByLabel('Officer').fill('Route B Test');
  const saved = page.waitForResponse((response) =>
    response.url().endsWith(`/api/findings/${id}/review`) && response.request().method() === 'POST');
  await page.getByRole('button', { name: 'Confirm finding' }).click();
  expect((await saved).status()).toBe(200);
  await expect(page.getByText('Saved: Confirmed')).toBeVisible();
  await expect(page.getByRole('region', { name: 'Observation confirmed' })).toBeVisible();

  await page.reload();
  await expect(page.getByRole('region', { name: 'Observation confirmed' })).toBeVisible();
  expect(await reviewedIds(request, 'CONFIRMED')).toContain(id);
});

test('not useful requires a reason', async ({ page, request }) => {
  const id = await unreviewedFindingId(request);
  await page.goto(`/findings/${encodeURIComponent(id)}`);
  await page.getByLabel('Officer').fill('Route B Test');
  await page.getByRole('button', { name: 'Not useful' }).click();
  await expect(page.getByRole('alert')).toContainText('Choose a reason');
});

test('filters narrow the list and an empty result shows the empty state', async ({ page }) => {
  await page.goto('/workbench');
  await expect(page.locator('ol[aria-label="Findings"] > li').first()).toBeVisible();
  await page.getByLabel('Search').fill('zz-no-such-value-zz');
  await expect(page.getByText('No findings match')).toBeVisible();
});

test('the funnel shows the pipeline stages from the API on one scale, with an em dash for a missing value', async ({ page, request }) => {
  const list = await (await request.get(`${API}/api/projects/${await projectId(request)}/findings`)).json();
  const confirmed = await (await request.get(`${API}/api/projects/${await projectId(request)}/findings?status=CONFIRMED`)).json();
  const survived = list.items.filter((item: { verdict: string }) =>
    item.verdict === 'CONFLICT' || item.verdict === 'INCONCLUSIVE').length;
  const stages: { stage: string; label: string; labelY: number; valueY: number; value: number | null }[] = [
    { stage: 'candidates', label: 'Candidates', labelY: 733, valueY: 729, value: list.candidates ?? null },
    { stage: 'survived', label: 'Survived challenge', labelY: 769, valueY: 765, value: survived },
    { stage: 'raised', label: 'Raised', labelY: 805, valueY: 801, value: list.total },
    { stage: 'confirmed', label: 'Confirmed', labelY: 841, valueY: 837, value: confirmed.total },
  ];
  const max = Math.max(0, ...stages.map((row) => row.value ?? 0));

  await page.goto('/workbench');
  const sheet = page.locator('[data-sheet]').filter({ hasText: 'How observations survived' });
  for (const row of stages) {
    await expect(sheet.locator(`span.rb-text[style*="left: 88px"][style*="top: ${row.labelY}px"]`)).toHaveText(row.label);
    await expect(sheet.locator(`span.rb-text[style*="left: 641px"][style*="top: ${row.valueY}px"]`))
      .toHaveText(row.value === null ? '—' : String(row.value));
    const bar = sheet.locator(`[data-stage="${row.stage}"]`);
    if (row.value === null || row.value <= 0 || max === 0) {
      await expect(bar).toHaveCount(0);
    } else {
      await expect(bar).toHaveCount(1);
      const width = await bar.evaluate((element) => parseFloat(getComputedStyle(element).width));
      expect(Math.abs(width - (344 * row.value) / max)).toBeLessThan(1);
    }
  }

  const coverage = await (await request.get(`${API}/api/projects/${await projectId(request)}/coverage`)).json();
  const checks = coverage.records.reduce((sum: number, record: { checked: number }) => sum + record.checked, 0);
  await expect(sheet.locator('span.rb-text[style*="left: 1088px"][style*="top: 503px"]')).toHaveText('Page checks');
  await expect(sheet.locator('span.rb-text[style*="left: 1086px"][style*="top: 526px"]')).toHaveText(String(checks));
});
