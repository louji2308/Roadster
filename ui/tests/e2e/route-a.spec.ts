import { expect, test, type Page } from '@playwright/test';

const apiBase = `http://127.0.0.1:${process.env.ROADSTER_E2E_API_PORT ?? '18765'}`;
const MACHINE_LINE = 'MACHINE-GENERATED — FOR OFFICER REVIEW';
const CORS = { 'Access-Control-Allow-Origin': '*' };

function trackApi(page: Page): string[] {
  const failures: string[] = [];
  page.on('response', (response) => {
    const url = new URL(response.url());
    if (url.pathname.startsWith('/api/') && response.status() !== 200 && response.status() !== 201 && response.status() !== 202) {
      failures.push(`${response.status()} ${url.pathname}`);
    }
  });
  return failures;
}

test('landing renders the drafting table and how-a-DPR-is-read screens from the API mode', async ({ page, request }) => {
  const failures = trackApi(page);
  const meta = await (await request.get(`${apiBase}/api/meta`)).json() as { mode: string };
  await page.goto('/');
  const main = page.getByRole('main');
  await expect(main.getByRole('region', { name: 'The drafting table' })).toBeVisible();
  await expect(main.getByText(MACHINE_LINE).first()).toBeVisible();
  await expect(main.getByText('Review the road,')).toBeVisible();
  await expect(page.locator('#how-a-dpr-is-read')).toBeVisible();
  await expect(main.getByRole('link', { name: 'Open dashboard' }).first()).toBeVisible();
  if (meta.mode === 'SYNTHETIC') {
    await expect(main.locator('.watermark[data-mode="SYNTHETIC"]').first()).toBeAttached();
  } else {
    await expect(main.getByText('REAL DATA').first()).toBeVisible();
  }
  expect(failures).toEqual([]);
});

test('landing shows an API error panel when meta cannot be read', async ({ page }) => {
  await page.route('**/api/meta', (route) => route.fulfill({ status: 500, headers: CORS, json: { code: 'DOWN', message: 'meta down', detail: null } }));
  await page.goto('/');
  await expect(page.getByText('API unreachable')).toBeVisible();
  await expect(page.getByRole('main').getByText('MODE UNAVAILABLE').first()).toBeVisible();
});

test('intake walks identify, package and review; a synthetic workspace is read to completion', async ({ page }) => {
  test.setTimeout(360_000);
  const failures = trackApi(page);
  await page.goto('/intake');
  await expect(page.getByRole('region', { name: 'New workspace · Identify' })).toBeVisible();
  await page.getByLabel('Project code').fill('ROUTE-A');
  await page.getByLabel('Design chainage').fill('0+000 – 5+000');
  await page.getByRole('button', { name: /Continue/ }).click();

  await expect(page.getByRole('region', { name: 'New workspace · Add package' })).toBeVisible();
  await expect(page.getByLabel('Use synthetic package')).toBeChecked();
  await page.getByRole('button', { name: /Continue/ }).click();

  await expect(page.getByRole('region', { name: 'New workspace · Review' })).toBeVisible();
  const start = page.getByRole('button', { name: /Start reading/ });
  await expect(start).toBeDisabled();
  await page.getByLabel('I understand observations are for officer review.').check();
  await start.click();

  await expect(page.getByRole('region', { name: 'Processing DPR' })).toBeVisible();
  await expect(page.getByRole('link', { name: /View completed run/ })).toBeVisible({ timeout: 300_000 });
  await expect(page.getByRole('region', { name: 'Run paused' })).toHaveCount(0);
  expect(failures).toEqual([]);
});

test('a failed run lands on the paused screen with the server message', async ({ page }) => {
  await page.route('**/api/jobs/**', (route) => route.fulfill({
    headers: CORS,
    json: {
      job_id: 'job-failed',
      status: 'FAILED',
      mode: 'SYNTHETIC',
      progress: { stage: 'Read', percent: 40 },
      error: { code: 'RUN_FAILED', message: 'Route A synthetic failure', detail: null },
    },
  }));
  await page.goto('/intake?step=identify');
  await page.getByLabel('Project code').fill('ROUTE-B');
  await page.getByLabel('Design chainage').fill('0+000 – 5+000');
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('region', { name: 'New workspace · Add package' })).toBeVisible();
  await page.getByRole('button', { name: /Continue/ }).click();
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();

  await expect(page.getByRole('region', { name: 'Run paused' })).toBeVisible();
  await expect(page.getByText('Route A synthetic failure')).toBeVisible();
  await expect(page.getByRole('button', { name: /Resume reading/ })).toBeEnabled();
});

test('a rejected project shows the API error on the identify step', async ({ page }) => {
  await page.route('**/api/projects', (route) => {
    if (route.request().method() !== 'POST') return route.continue();
    return route.fulfill({ status: 409, headers: CORS, json: { code: 'PROJECT_EXISTS', message: 'project exists', detail: null } });
  });
  await page.goto('/intake');
  await page.getByLabel('Project code').fill('ROUTE-C');
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('alert')).toContainText('PROJECT_EXISTS: project exists');
  await expect(page.getByRole('region', { name: 'New workspace · Identify' })).toBeVisible();
});

test('an invalid chainage keeps the workspace on identify', async ({ page }) => {
  await page.goto('/intake');
  await page.getByLabel('Project code').fill('ROUTE-D');
  await page.getByLabel('Design chainage').fill('five to ten');
  await expect(page.getByRole('button', { name: /Continue/ })).toBeDisabled();
  await expect(page.getByRole('alert')).toContainText('Chainage must read like 0+000 – 5+000.');
});
