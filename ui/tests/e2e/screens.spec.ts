import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';
import { buildPackage, confirmFileTypes, startReading, uploadPackage } from './support';

const CODE = 'E2E-SHOTS-01';
const screensDir = fileURLToPath(new URL('../../../docs/screens/', import.meta.url));

test.use({ viewport: { width: 1440, height: 900 } });

test('screenshots of the real run on the generated package', async ({ page }, testInfo) => {
  mkdirSync(screensDir, { recursive: true });
  const zipPath = buildPackage(testInfo);

  await page.goto('/intake');
  await page.getByLabel('Project code').fill(CODE);
  await page.getByLabel('Design chainage').fill('0+000 to 5+000');
  const next = page.getByRole('button', { name: 'Continue' });
  await expect(next).toBeEnabled();
  await page.screenshot({ path: join(screensDir, 'intake-identify.png'), fullPage: true });

  await next.click();
  await expect(page.getByRole('heading', { name: /Add package$/ })).toBeVisible();
  await page.getByLabel('Choose the DPR package').setInputFiles(zipPath);
  await expect(page.getByRole('button', { name: 'Continue' })).toBeEnabled();
  await page.screenshot({ path: join(screensDir, 'intake-package.png'), fullPage: true });

  await uploadPackage(page, zipPath);
  await confirmFileTypes(page);
  await page.screenshot({ path: join(screensDir, 'intake-review.png'), fullPage: true });

  await startReading(page);

  await page.goto('/workbench');
  await expect(page.getByRole('link', { name: /^Open finding / }).first().or(page.getByText('No findings for this run', { exact: true }))).toBeVisible({ timeout: 30_000 });
  await page.screenshot({ path: join(screensDir, 'workbench.png'), fullPage: true });

  await page.goto('/coverage');
  await expect(page.getByText(/^Loading/)).toHaveCount(0, { timeout: 30_000 });
  await page.screenshot({ path: join(screensDir, 'coverage.png'), fullPage: true });

  await page.goto('/accuracy');
  await expect(page.getByText(/^Loading/)).toHaveCount(0, { timeout: 30_000 });
  await page.screenshot({ path: join(screensDir, 'accuracy.png'), fullPage: true });
});
