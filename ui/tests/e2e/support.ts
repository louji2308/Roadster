import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, type Page, type TestInfo } from '@playwright/test';

export const API_BASE = process.env.ROADSTER_E2E_API_BASE ?? 'http://127.0.0.1:18765';
export const COMPLETE_COPY = 'The run is complete. Findings are ready for officer review.';
export const RUN_TIMEOUT_MS = 5 * 60 * 1000;

const repoRoot = fileURLToPath(new URL('../../../', import.meta.url));

/** Builds the generated package in code (tools/make_ui_package.py) and returns the zip path. */
export function buildPackage(testInfo: TestInfo): string {
  const zipPath = join(testInfo.outputDir, 'generated-dpr.zip');
  execFileSync('uv', ['run', '--offline', 'python', join(repoRoot, 'tools', 'make_ui_package.py'), zipPath], {
    cwd: repoRoot,
    stdio: 'pipe',
  });
  return zipPath;
}

/** Identify step: creates a workspace with a unique code and lands on Add package. */
export async function createWorkspace(page: Page, code: string): Promise<void> {
  await page.goto('/intake');
  await page.getByLabel('Project code').fill(code);
  await page.getByLabel('Design chainage').fill('0+000 to 5+000');
  const next = page.getByRole('button', { name: 'Continue' });
  await expect(next).toBeEnabled();
  await next.click();
  await expect(page.getByRole('heading', { name: /Add package$/ })).toBeVisible();
}

/** Add package step: uploads the zip and lands on Review once the server has listed it. */
export async function uploadPackage(page: Page, zipPath: string): Promise<void> {
  await page.getByLabel('Choose the DPR package').setInputFiles(zipPath);
  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByRole('heading', { name: /Review$/ })).toBeVisible();
}

/** Review step: checks the listed file types and confirms the one the name does not reveal. */
export async function confirmFileTypes(page: Page): Promise<void> {
  const files = page.getByRole('region', { name: 'Package files' });
  await expect(files.getByRole('row', { name: /dpr\/report\.pdf/ })).toContainText('DPR report');
  await expect(files.getByRole('row', { name: /dpr\/schedule_b\.pdf/ })).toContainText('Schedule B');
  await expect(files.getByRole('row', { name: /dpr\/annex\.pdf/ })).toContainText('type not confirmed');
  await page.getByLabel('Type for dpr/annex.pdf').selectOption('DRAWING');
  await expect(page.getByRole('status').filter({ hasText: 'dpr/annex.pdf is now Drawing' })).toBeVisible();
  await expect(files.getByRole('row', { name: /dpr\/annex\.pdf/ })).toContainText('Drawing');
  await expect(files.getByRole('row', { name: /dpr\/cost\.xlsx/ })).toContainText('Cost workbook');
}

/** Review step: starts the run and waits on the processing screen for COMPLETED, or fails with the run's error. */
export async function startReading(page: Page): Promise<void> {
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: 'Start reading' }).click();
  const complete = page.getByText(COMPLETE_COPY);
  const failed = page.getByRole('heading', { name: 'Run failed' });
  await expect(complete.or(failed)).toBeVisible({ timeout: RUN_TIMEOUT_MS });
  if (await failed.isVisible()) {
    const error = await page.locator('dl dt:text-is("Error") + dd').textContent();
    throw new Error(`The run failed: ${error ?? 'no error reported'}`);
  }
}

/** The id of the workspace created with this code, as the API lists it. */
export async function projectIdFor(page: Page, code: string): Promise<string> {
  const response = await page.request.get(`${API_BASE}/api/projects`);
  const body = (await response.json()) as { items: { id: string; code: string }[] };
  const found = body.items.find((item) => item.code === code);
  if (!found) throw new Error(`the API does not list a workspace with code ${code}`);
  return found.id;
}
