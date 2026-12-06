import { expect, test, type APIRequestContext, type Page } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

// A workspace created in the UI has no recorded run. Real API, no mocks, no sample data.
const apiBase = `http://127.0.0.1:${process.env.ROADSTER_E2E_API_PORT ?? '18765'}`;
const CODE = 'NP-E2E-07';
const DEMO_TOKENS = [/DEMO-A/, /SYN-DPR-001/, /SYN-PROJECT-01/, /REV 02/, /Revision 02/, /EASTBANK/i];
const WORKSPACE_PAGES = ['/workbench', '/coverage', '/spine', '/unmapped', '/exports', '/accuracy'];

async function projectIdFor(request: APIRequestContext, code: string): Promise<string> {
  const body = (await (await request.get(`${apiBase}/api/projects`)).json()) as { items: { id: string; code: string }[] };
  const found = body.items.find((item) => item.code === code);
  if (!found) throw new Error(`workspace ${code} is not listed by the API`);
  return found.id;
}

async function expectNoDemoCopy(page: Page) {
  const text = (await page.locator('main').allTextContents()).join(' ');
  for (const token of DEMO_TOKENS) {
    expect(text, `demo token ${token} on ${new URL(page.url()).pathname}`).not.toMatch(token);
  }
}

test('a new workspace is created, its package is checked and not read, and its screens show no demo data', async ({ page, request }) => {
  const emptyFolder = mkdtempSync(join(tmpdir(), 'roadster-new-package-'));
  const missingFolder = join(emptyFolder, 'missing');

  await page.goto('/intake');
  await page.getByLabel('Project code').fill(CODE);
  await page.getByLabel('Design chainage').fill('12+000 - 41+500');
  await page.getByRole('button', { name: /Continue/ }).click();

  await expect(page.getByRole('region', { name: /Add package/ })).toBeVisible();
  await expect(page.getByLabel('Use synthetic package')).toBeChecked();
  await page.getByLabel('Use synthetic package').uncheck();
  await page.getByLabel('Local folder path').fill(missingFolder);
  await page.getByRole('button', { name: /Continue/ }).click();

  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await expectNoDemoCopy(page);
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();
  await expect(page.getByRole('alert')).toContainText('PATH_NOT_FOUND');

  await page.getByRole('button', { name: /Back/ }).click();
  await page.getByLabel('Local folder path').fill(emptyFolder);
  await page.getByRole('button', { name: /Continue/ }).click();
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();

  await expect(page.getByRole('region', { name: 'Run paused' })).toBeVisible();
  await expect(page.getByText(/does not read packages into a new workspace yet/)).toBeVisible();
  await expectNoDemoCopy(page);

  const id = await projectIdFor(request, CODE);
  const findings = await request.get(`${apiBase}/api/projects/${id}/findings`);
  expect(findings.status()).toBe(409);
  expect((await findings.json()).code).toBe('NOT_RUN');

  for (const path of WORKSPACE_PAGES) {
    await page.goto(path);
    await expect(page.locator('main').getByText('Not run', { exact: true }).first(), path).toBeVisible();
    await expectNoDemoCopy(page);
  }

  await page.goto('/');
  await expect(page.getByRole('main').getByText(CODE).first()).toBeVisible();
  await expectNoDemoCopy(page);
});

test('the intake identify step shows no demo workspace before one is created', async ({ page }) => {
  await page.goto('/intake');
  await expect(page.getByLabel('Project code')).toBeVisible();
  await expectNoDemoCopy(page);
});
