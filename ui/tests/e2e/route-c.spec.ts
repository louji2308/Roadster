import { test, expect, type Page } from '@playwright/test';

const project = { id: 'proj-1', code: 'SYN-1', name: 'Synthetic package', mode: 'SYNTHETIC', created_at: '2026-12-07T00:00:00Z' };
const MACHINE = 'MACHINE-GENERATED — FOR OFFICER REVIEW';

const coverage = (overrides: Record<string, unknown> = {}) => ({
  mode: 'SYNTHETIC',
  records: [
    { rule_id: 'header_mapping', eligible: 10, checked: 8, unassessed: 2, reviewed: 0, unreadable_pages: [] },
    { rule_id: 'span_count', eligible: 20, checked: 17, unassessed: 3, reviewed: 0, unreadable_pages: [44, 45] },
  ],
  ...overrides,
});

const spine = (overrides: Record<string, unknown> = {}) => ({
  mode: 'SYNTHETIC',
  assets: [
    { id: 'BR-1', asset_type: 'bridge', chainage_m: '1250.00', basis: 'DESIGN' },
    { id: 'BR-1', asset_type: 'bridge', chainage_m: '1190.00', basis: 'EXISTING' },
  ],
  claims: [
    {
      id: 'claim-design', entity_type: 'span', entity_key: 'BR-1', attribute: 'span_count', literal: '4 spans',
      basis: 'DESIGN', chainage_m: '1250.00', anchor: { doc_id: 'DOC-DESIGN', revision: 'r1', location: { page: 1, bbox: [0, 0, 1, 1] }, extractor: 'synthetic', confidence: 'HIGH' },
    },
    {
      id: 'claim-existing', entity_type: 'span', entity_key: 'BR-1', attribute: 'span_count', literal: '3 spans',
      basis: 'EXISTING', chainage_m: '1190.00', anchor: { doc_id: 'DOC-EXIST', revision: 'r1', location: { page: 2, bbox: [0, 0, 1, 1] }, extractor: 'synthetic', confidence: 'HIGH' },
    },
  ],
  ...overrides,
});

async function mockProject(page: Page, path: string, body: unknown, status = 200, delayMs = 0) {
  await page.route('**/api/projects', (route) => route.fulfill({ json: { mode: 'SYNTHETIC', items: [project] } }));
  await page.route(`**/api/projects/proj-1/${path}`, async (route) => {
    if (delayMs) await new Promise((resolve) => setTimeout(resolve, delayMs));
    await route.fulfill({ status, json: body });
  });
}

test.describe('Route C coverage record', () => {
  test('renders the certificate from the server with the machine-generated band', async ({ page }) => {
    await mockProject(page, 'coverage', coverage());
    await page.goto('/coverage');
    await expect(page.getByRole('note')).toHaveText(MACHINE);
    await expect(page.getByText('2 pages could not be read', { exact: true })).toBeVisible();
    await expect(page.getByText('header_mapping', { exact: true })).toBeVisible();
    await expect(page.getByText('8 / 10', { exact: true })).toBeVisible();
    await expect(page.getByText('44, 45', { exact: true })).toBeVisible();
    await expect(page.getByText('SYNTHETIC', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('Not scored')).toHaveCount(0);
  });

  test('shows the loading state while the server is working', async ({ page }) => {
    await mockProject(page, 'coverage', coverage(), 200, 800);
    await page.goto('/coverage');
    await expect(page.getByText('Loading coverage', { exact: true })).toBeVisible();
    await expect(page.getByText('header_mapping', { exact: true })).toBeVisible();
  });

  test('shows an error with retry and never a score', async ({ page }) => {
    await mockProject(page, 'coverage', { code: 'HTTP_ERROR', message: 'boom' }, 500);
    await page.goto('/coverage');
    await expect(page.getByText('Coverage could not load', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Retry' })).toBeVisible();
    await expect(page.getByText('Not scored')).toHaveCount(0);
  });

  test('shows an empty state when no rule has run', async ({ page }) => {
    await mockProject(page, 'coverage', coverage({ records: [] }));
    await page.goto('/coverage');
    await expect(page.getByText('No coverage yet', { exact: true })).toBeVisible();
  });

  test('reports no unread pages when the server lists none', async ({ page }) => {
    await mockProject(page, 'coverage', coverage({
      records: [{ rule_id: 'header_mapping', eligible: 4, checked: 4, unassessed: 0, reviewed: 0, unreadable_pages: [] }],
    }));
    await page.goto('/coverage');
    await expect(page.getByText('Every page was read', { exact: true })).toBeVisible();
    await expect(page.getByText('No unreadable pages reported.', { exact: true })).toBeVisible();
  });
});

test.describe('Route C chainage spine', () => {
  test('design view places design claims at their chainage', async ({ page }) => {
    await mockProject(page, 'chainage-spine', spine());
    await page.goto('/spine');
    await expect(page.getByText('Design position 1+250', { exact: true })).toBeVisible();
    await expect(page.getByText('Same bridge · 60 m basis shift.', { exact: true })).toBeVisible();
    await expect(page.locator('[data-marker="claim-design"]')).toHaveAttribute('data-flagged', 'true');
    await expect(page.locator('[data-marker="claim-existing"]')).toHaveCount(0);
    await expect(page.getByText('DOC-DESIGN', { exact: true })).toBeVisible();
    await expect(page.getByRole('note')).toHaveText(MACHINE);
  });

  test('existing view switches the basis from the query string', async ({ page }) => {
    await mockProject(page, 'chainage-spine', spine());
    await page.goto('/spine?basis=existing');
    await expect(page.getByText('Existing position 1+190', { exact: true })).toBeVisible();
    await expect(page.locator('[data-marker="claim-existing"]')).toBeVisible();
    await expect(page.locator('[data-marker="claim-design"]')).toHaveCount(0);
  });

  test('shows an empty state when no chainage is available', async ({ page }) => {
    await mockProject(page, 'chainage-spine', spine({ assets: [], claims: [] }));
    await page.goto('/spine');
    await expect(page.getByText('No chainage spine yet', { exact: true })).toBeVisible();
  });

  test('shows an error with retry and never a score', async ({ page }) => {
    await mockProject(page, 'chainage-spine', { code: 'HTTP_ERROR', message: 'boom' }, 500);
    await page.goto('/spine');
    await expect(page.getByText('Chainage spine could not load', { exact: true })).toBeVisible();
    await expect(page.getByText('Not scored')).toHaveCount(0);
  });
});
