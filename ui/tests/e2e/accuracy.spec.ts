import { test, expect } from '@playwright/test';

test('accuracy distinguishes not scored from API errors', async ({ page }) => {
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ json: { mode: 'SYNTHETIC', run_id: null, accuracy: null, coverage: [] } }));
  await page.goto('/accuracy');
  await expect(page.getByText('Not scored', { exact: true })).toBeVisible();
  await page.unrouteAll({ behavior: 'wait' });
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ status: 500, body: 'failure' }));
  await page.reload();
  await expect(page.getByText('Error loading accuracy', { exact: true })).toBeVisible();
  await expect(page.getByText('Not scored', { exact: true })).toHaveCount(0);
});

test('accuracy displays an inconsistent run error', async ({ page }) => {
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ json: {
    mode: 'SYNTHETIC', run_id: 'run-one', accuracy: {
      sample_size: 1, precision: 1, recall: 1, false_positives: 0, false_negatives: 0,
    }, coverage: [],
  } }));
  await page.route('**/api/assurance/detail?*', (route) => route.fulfill({
    status: 409, json: { code: 'HTTP_ERROR', message: 'Inconsistent assurance run_id' },
  }));
  await page.goto('/accuracy');
  await expect(page.getByText('Error loading accuracy', { exact: true })).toBeVisible();
  await expect(page.getByText('Inconsistent assurance run_id')).toBeVisible();
  await expect(page.getByText('Not scored', { exact: true })).toHaveCount(0);
});
