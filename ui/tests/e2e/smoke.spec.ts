import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

test('shell labels machine output and uses the server mode', async ({ page }) => {
  await page.route('**/api/meta', (route) => route.fulfill({
    json: { contract_version: 'test', mode: 'REAL' },
  }));
  await page.goto('/');
  await expect(page.getByRole('banner').getByText('MACHINE-GENERATED — FOR OFFICER REVIEW')).toBeVisible();
  await expect(page.getByRole('banner').getByText('SYNTHETIC DEMONSTRATION')).toHaveCount(0);
});

test('landing to finding: not useful review persists after reload', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('navigation', { name: 'Primary' }).getByRole('link', { name: 'Workbench' }).click();
  await expect(page.getByRole('heading', { name: 'Officer Workbench' })).toBeVisible();
  await page.getByRole('link', { name: 'Open finding' }).first().click();
  await expect(page.getByRole('heading', { name: /^Finding / })).toBeVisible();
  const findingId = decodeURIComponent(new URL(page.url()).pathname.split('/').pop()!);
  await page.getByRole('button', { name: 'Not useful', exact: true }).click();
  await page.getByLabel('Reason').selectOption('DUPLICATE');
  await page.getByRole('button', { name: 'Save review' }).click();
  await expect(page.getByText('Review status: Not useful')).toBeVisible();
  const reviews = JSON.parse(readFileSync(join(process.env.ROADSTER_E2E_DATA_DIR!, 'reviews.json'), 'utf8'));
  expect(reviews[findingId]).toMatchObject({ status: 'NOT_USEFUL', reason_code: 'DUPLICATE' });
  await page.reload();
  await expect(page.getByText('Review status: Not useful')).toBeVisible();
});
