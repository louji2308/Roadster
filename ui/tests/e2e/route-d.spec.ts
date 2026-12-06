import { expect, test, type Page, type Route } from '@playwright/test';

const modeMock = { contract_version: '1.0.0', mode: 'SYNTHETIC' };

function rule(overrides: Record<string, unknown> = {}) {
  return {
    id: 'RC-01',
    title: 'Pavement layer thickness against the design output',
    parameter: 'pavement_thickness_mm',
    provision_ids: ['PROV-IRC37-2018-THICKNESS'],
    provenance: 'A',
    status: 'ACTIVE',
    owner: null,
    ...overrides,
  };
}

async function mockMeta(page: Page) {
  await page.route('**/api/meta', (route) => route.fulfill({ json: modeMock }));
}

function collectErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error' && !message.location().url.includes('favicon')) {
      errors.push(message.text());
    }
  });
  page.on('pageerror', (error) => errors.push(error.message));
  return errors;
}

test.describe('rules: rule registry and rule demoted', () => {
  test('registry lists the rules the API returns, labelled SYNTHETIC, with no demoted panel', async ({ page }) => {
    const errors = collectErrors(page);
    await mockMeta(page);
    await page.route('**/api/rules', (route) => route.fulfill({
      json: {
        mode: 'SYNTHETIC',
        items: [rule(), rule({ id: 'RC-02', title: 'Subgrade CBR against the traffic', parameter: 'subgrade_cbr_pct', provenance: 'B' })],
      },
    }));
    await page.goto('/rules');
    await expect(page.getByText('Rule registry', { exact: true })).toBeVisible();
    await expect(page.getByText('RULES   /   GOVERNANCE', { exact: true })).toBeVisible();
    await expect(page.locator('[data-rule="RC-01"]')).toContainText('RC-01 · Pavement layer thickness');
    await expect(page.locator('[data-rule="RC-02"]')).toContainText('subgrade_cbr_pct');
    await expect(page.locator('[data-rule="RC-02"]')).toContainText('Active');
    await expect(page.getByText('SYNTHETIC', { exact: true })).toBeVisible();
    await expect(page.getByText('Rule demoted to Advisory')).toHaveCount(0);
    await expect(page.getByText('Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement.')).toBeVisible();
    expect(errors).toEqual([]);
  });

  test('a demoted rule shows the panel, and restore calls the endpoint and reloads the registry', async ({ page }) => {
    const errors = collectErrors(page);
    await mockMeta(page);
    let restored = false;
    await page.route('**/api/rules', (route) => route.fulfill({
      json: { mode: 'SYNTHETIC', items: [rule({ id: 'RC-02', status: restored ? 'ACTIVE' : 'ADVISORY_ONLY' })] },
    }));
    await page.route('**/api/rules/RC-02/restore', async (route: Route) => {
      expect(route.request().method()).toBe('POST');
      restored = true;
      await route.fulfill({ json: { rule_id: 'RC-02', restored: true, mode: 'SYNTHETIC' } });
    });
    await page.goto('/rules');
    await expect(page.getByText('Rule demoted to Advisory', { exact: true })).toBeVisible();
    await expect(page.locator('[data-rule="RC-02"]')).toContainText('Demoted');
    const restoreRequest = page.waitForRequest((request) => request.url().endsWith('/api/rules/RC-02/restore') && request.method() === 'POST');
    await page.getByRole('button', { name: 'Restore rule' }).click();
    await restoreRequest;
    await expect(page.getByText('Rule demoted to Advisory', { exact: true })).toHaveCount(0);
    await expect(page.locator('[data-rule="RC-02"]')).toContainText('Active');
    expect(errors).toEqual([]);
  });

  test('a rules API failure is shown as an error, not as an empty registry', async ({ page }) => {
    await mockMeta(page);
    await page.route('**/api/rules', (route) => route.fulfill({ status: 500, json: { code: 'INTERNAL', message: 'boom', detail: null } }));
    await page.goto('/rules');
    await expect(page.getByRole('alert')).toContainText('Rules could not be loaded.');
    await expect(page.getByText('No rules are registered.')).toHaveCount(0);
  });
});

function scoreboard(overrides: Record<string, unknown> = {}) {
  return { mode: 'SYNTHETIC', run_id: 'run-aaaaaaaaaaaa', accuracy: null, coverage: [], ...overrides };
}

function detail(overrides: Record<string, unknown> = {}) {
  return {
    mode: 'SYNTHETIC',
    watermark: 'SYNTHETIC',
    status: 'scored',
    run_id: 'run-aaaaaaaaaaaa',
    manifest_seed: 7,
    accuracy: { sample_size: 2, precision: 0.5, recall: 0.5, false_positives: 1, false_negatives: 1 },
    coverage: [],
    families: [
      {
        family: 'D01', title: 'Arithmetic/total error', kind: 'defect', expected: 10, detected: 9, raised: 9, unanchored: 0,
        recall: { value: 0.9, numerator: 9, denominator: 10, wilson95: [0.5959, 0.9821] },
        precision: { value: 1, numerator: 9, denominator: 9, wilson95: [0.7, 1] },
      },
      {
        family: 'D02', title: 'Numerals not equal to words', kind: 'defect', expected: 1, detected: 0, raised: 0, unanchored: 0,
        recall: { value: 0, numerator: 0, denominator: 1, wilson95: [0, 0.7935] }, precision: null,
      },
      {
        family: 'HN01', title: 'Hard negative: stays silent', kind: 'hard_negative', expected: 2, detected: null, raised: 1, unanchored: 1,
        recall: null, precision: null,
      },
    ],
    misses: [{ id: 'D02-01', family: 'D02', title: 'Numerals not equal to words', reason: 'no raised finding in family' }],
    hard_negatives: { total: 2, violations: 1, silent: 1 },
    overall: { precision: { value: 0.9, numerator: 9, denominator: 10, wilson95: [0.5, 1] } },
    advisory: null,
    accuracy_state: 'SCORED',
    ...overrides,
  };
}

async function mockAssurance(page: Page, detailBody: object, scoreboardBody: object = scoreboard(), status = 200) {
  await mockMeta(page);
  await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ json: scoreboardBody }));
  await page.route('**/api/assurance/detail', (route) => route.fulfill({ status, json: detailBody }));
}

test.describe('accuracy: assurance and misses', () => {
  test('a scored run shows the server state, Wilson intervals as given, and the misses', async ({ page }) => {
    const errors = collectErrors(page);
    await mockAssurance(page, detail(), scoreboard({ accuracy: { sample_size: 2, precision: 0.5, recall: 0.5, false_positives: 1, false_negatives: 1 } }));
    await page.goto('/accuracy');
    await expect(page.getByText('What the checks caught', { exact: true })).toBeVisible();
    await expect(page.getByText(/accuracy_state\s+SCORED/)).toBeVisible();
    await expect(page.getByText('Recall by defect family', { exact: true })).toBeVisible();
    await expect(page.getByText('95% [0.5959, 0.9821]', { exact: true })).toBeVisible();
    await expect(page.getByText(/1 MISSED/)).toBeVisible();
    await expect(page.getByText('no raised finding in family', { exact: true })).toBeVisible();
    await expect(page.getByText(/Hard negatives: 1 of 2 stayed silent\./)).toBeVisible();
    await expect(page.getByText('SYNTHETIC', { exact: true })).toBeVisible();
    expect(errors).toEqual([]);
  });

  test('an API error is shown as an error, never as unscored', async ({ page }) => {
    await mockMeta(page);
    await page.route('**/api/assurance/scoreboard', (route) => route.fulfill({ status: 500, body: 'failure' }));
    await page.route('**/api/assurance/detail', (route) => route.fulfill({ json: detail({ accuracy_state: 'UNSCORED' }) }));
    await page.goto('/accuracy');
    await expect(page.getByRole('alert')).toContainText('Error loading accuracy');
    await expect(page.getByText(/accuracy_state\s+UNSCORED/)).toHaveCount(0);
  });

  for (const [state, copy] of [
    ['UNSCORED', 'No assurance run is recorded yet.'],
    ['STALE', 'The findings or manifest changed after this run was recorded.'],
    ['INVALID_ARTIFACT', 'The recorded run file failed its schema or hash checks.'],
  ] as const) {
    test(`state ${state} shows no figures and says so`, async ({ page }) => {
      await mockAssurance(page, detail({ accuracy_state: state, accuracy: null, families: [], misses: [], hard_negatives: null, overall: null, run_id: null, status: 'not run' }), scoreboard());
      await page.goto('/accuracy');
      await expect(page.getByText(new RegExp(`accuracy_state\\s+${state}`))).toBeVisible();
      await expect(page.getByText(copy)).toBeVisible();
      await expect(page.getByText('Recall by defect family', { exact: true })).toHaveCount(0);
    });
  }

  test('an undefined metric is shown as not defined, with the counts', async ({ page }) => {
    await mockAssurance(page, detail({
      accuracy_state: 'UNDEFINED',
      accuracy: { sample_size: 1, precision: null, recall: 0, false_positives: 0, false_negatives: 1 },
      overall: { precision: null },
    }));
    await page.goto('/accuracy');
    await expect(page.getByText(/accuracy_state\s+UNDEFINED/)).toBeVisible();
    await expect(page.getByText('Precision is not defined: no raised finding maps to a planted defect.')).toBeVisible();
  });

  test('the precision card and the table read the same mapped and matched figures', async ({ page }) => {
    await mockAssurance(page, detail({
      accuracy: { sample_size: 2, precision: 0.8421, recall: 0.6087, false_positives: 3, false_negatives: 9 },
      overall: {
        precision: { value: 0.8421, numerator: 16, denominator: 19, wilson95: [0.6, 0.9] },
        mapped_raised: 19,
        anchored_raised: 16,
        unmatched_raised: 3,
        duplicate_anchored: 2,
      },
    }));
    await page.goto('/accuracy');
    await expect(page.getByText('Precision: 16 of 19 raised findings map to a planted defect (84%).')).toBeVisible();
    await expect(page.getByText('Mapped raised 19 = 16 matched + 3 false positives · 2 matches repeat a defect already found')).toBeVisible();
  });
});
