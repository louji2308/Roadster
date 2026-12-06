import { expect, test } from '@playwright/test';

const MACHINE_BAND = 'MACHINE-GENERATED — FOR OFFICER REVIEW';

test('findings list opens a finding with evidence and review controls', async ({ page }) => {
  await page.goto('/workbench');
  await expect(page.getByRole('heading', { name: 'Officer Workbench' })).toBeVisible();

  const rows = page.locator('ol[aria-label="Findings"] > li');
  await expect(rows.first()).toBeVisible();
  await rows.first().locator('a').click();

  await expect(page.getByRole('heading', { level: 1 })).toContainText('·');
  await expect(page.getByRole('region', { name: /Evidence pair/ })).toBeVisible();
  await expect(page.getByText(MACHINE_BAND).first()).toBeVisible();
  await expect(page.getByRole('button', { name: 'Confirm finding' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Not useful' })).toBeVisible();
});

test('not useful requires a reason', async ({ page }) => {
  await page.goto('/workbench');
  await page.locator('ol[aria-label="Findings"] > li a').first().click();
  await page.getByLabel('Officer').fill('Test Officer');
  await page.getByRole('button', { name: 'Not useful' }).click();
  await expect(page.getByRole('alert')).toContainText('Choose a reason');
});

test('filters narrow the list and an empty result shows the empty state', async ({ page }) => {
  await page.goto('/workbench');
  await expect(page.locator('ol[aria-label="Findings"] > li').first()).toBeVisible();
  await page.getByLabel('Search').fill('zz-no-such-value-zz');
  await expect(page.getByText('No findings match')).toBeVisible();
});
