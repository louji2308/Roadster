import { test, expect, type Page } from '@playwright/test';

type Rate = { value: number; numerator: number; denominator: number; wilson95: [number, number] | null } | null;

const accuracy = (overrides: Record<string, unknown> = {}) => ({
  sample_size: 2, precision: 1, recall: 1, false_positives: 0, false_negatives: 0, ...overrides,
});

const detail = (state: string, runId: string | null, overrides: Record<string, unknown> = {}) => ({
  mode: 'SYNTHETIC', watermark: 'SYNTHETIC', status: runId ? 'scored' : 'not run', run_id: runId,
  accuracy_state: state, accuracy: null, coverage: [], families: [], misses: [], hard_negatives: null, overall: null,
  ...overrides,
});

async function mockAssurance(page: Page, scoreboard: object, detailBody: object, detailStatus = 200) {
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ json: scoreboard }));
  await page.route('**/api/assurance/detail**', (route) => route.fulfill({
    status: detailStatus, json: detailBody,
  }));
}

test('accuracy shows UNSCORED when no run is recorded', async ({ page }) => {
  await mockAssurance(page,
    { mode: 'SYNTHETIC', run_id: null, accuracy: null, coverage: [] },
    detail('UNSCORED', null));
  await page.goto('/accuracy');
  await expect(page.getByText('Unscored', { exact: true })).toBeVisible();
  await expect(page.getByText('State: UNSCORED.', { exact: false })).toBeVisible();
  await expect(page.getByText('Error loading accuracy', { exact: true })).toHaveCount(0);
});

test('accuracy shows SCORED figures from a recorded run', async ({ page }) => {
  const rate: Rate = { value: 1, numerator: 2, denominator: 2, wilson95: [0.34, 1] };
  await mockAssurance(page,
    { mode: 'SYNTHETIC', run_id: 'run-scored', accuracy: accuracy(), coverage: [] },
    detail('SCORED', 'run-scored', {
      accuracy: accuracy(),
      overall: { precision: rate, recall: rate },
      families: [{ family: 'family-a', detected: 2, expected: 2, recall: rate }],
    }));
  await page.goto('/accuracy');
  await expect(page.getByText('Scored run', { exact: true })).toBeVisible();
  await expect(page.getByText('Precision: 100.0% (n=2)')).toBeVisible();
  await expect(page.getByText('family-a: 2 / 2')).toBeVisible();
});

test('accuracy shows STALE without figures', async ({ page }) => {
  await mockAssurance(page,
    { mode: 'SYNTHETIC', run_id: 'run-stale', accuracy: null, coverage: [] },
    detail('STALE', 'run-stale'));
  await page.goto('/accuracy');
  await expect(page.getByText('Stale run', { exact: true })).toBeVisible();
  await expect(page.getByText('Precision:')).toHaveCount(0);
  await expect(page.getByText('Unscored', { exact: true })).toHaveCount(0);
});

test('accuracy shows UNDEFINED metrics as not defined, with counts', async ({ page }) => {
  await mockAssurance(page,
    { mode: 'SYNTHETIC', run_id: 'run-undefined', accuracy: null, coverage: [] },
    detail('UNDEFINED', 'run-undefined', {
      accuracy: accuracy({ sample_size: 1, precision: null, recall: 0, false_negatives: 1 }),
      overall: { precision: null, recall: null },
    }));
  await page.goto('/accuracy');
  await expect(page.getByText('Undefined metric', { exact: true })).toBeVisible();
  await expect(page.getByText('Precision: not defined (denominator is zero)')).toBeVisible();
  await expect(page.getByText('false negatives: 1', { exact: false })).toBeVisible();
});

test('accuracy shows INVALID_ARTIFACT for a corrupt run file', async ({ page }) => {
  await mockAssurance(page,
    { mode: 'SYNTHETIC', run_id: null, accuracy: null, coverage: [] },
    detail('INVALID_ARTIFACT', null, { status: 'invalid' }));
  await page.goto('/accuracy');
  await expect(page.getByText('Invalid artifact', { exact: true })).toBeVisible();
  await expect(page.getByText('Unscored', { exact: true })).toHaveCount(0);
});

test('accuracy distinguishes API_ERROR from unscored', async ({ page }) => {
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ status: 500, body: 'failure' }));
  await page.goto('/accuracy');
  await expect(page.getByText('Error loading accuracy', { exact: true })).toBeVisible();
  await expect(page.getByText('API_ERROR', { exact: true })).toBeVisible();
  await expect(page.getByText('Unscored', { exact: true })).toHaveCount(0);
});

test('accuracy displays an inconsistent run error', async ({ page }) => {
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ json: {
    mode: 'SYNTHETIC', run_id: 'run-one', accuracy: accuracy(), coverage: [],
  } }));
  await page.route('**/api/assurance/detail**', (route) => route.fulfill({
    status: 409, json: { code: 'HTTP_ERROR', message: 'Inconsistent assurance run_id' },
  }));
  await page.goto('/accuracy');
  await expect(page.getByText('Error loading accuracy', { exact: true })).toBeVisible();
  await expect(page.getByText('Inconsistent assurance run_id')).toBeVisible();
  await expect(page.getByText('Unscored', { exact: true })).toHaveCount(0);
});
