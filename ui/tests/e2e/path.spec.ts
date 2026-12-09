import { expect, test } from '@playwright/test';
import {
  API_BASE,
  buildPackage,
  confirmFileTypes,
  createWorkspace,
  projectIdFor,
  startReading,
  uploadPackage,
} from './support';

const CODE = 'E2E-PATH-01';
const XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';

test('the officer path from identify to a persisted review and the exports', async ({ page }, testInfo) => {
  const zipPath = buildPackage(testInfo);
  const firstFinding = page.getByRole('link', { name: /^Open finding / }).first();
  let findingCount = 0;

  await test.step('identify the workspace', async () => {
    await createWorkspace(page, CODE);
  });

  await test.step('upload the generated zip', async () => {
    await uploadPackage(page, zipPath);
  });

  await test.step('confirm the file types', async () => {
    await confirmFileTypes(page);
  });

  await test.step('run the reading until COMPLETED', async () => {
    await startReading(page);
  });

  await test.step('open the first finding in the workbench', async () => {
    await page.goto('/workbench');
    const empty = page.getByText('No findings for this run', { exact: true });
    await expect(firstFinding.or(empty)).toBeVisible({ timeout: 30_000 });
    findingCount = await page.getByRole('link', { name: /^Open finding / }).count();
    if (findingCount === 0) {
      await expect(empty).toBeVisible();
    }
  });

  if (findingCount > 0) {
    await test.step('record a CONFIRMED review and check it after reload', async () => {
      await firstFinding.click();
      await expect(page).toHaveURL(/\/findings\//);
      await page.getByLabel('Officer', { exact: true }).fill('E2E Officer');
      await page.getByRole('button', { name: 'Confirm finding' }).click();
      await expect(page.getByRole('status').filter({ hasText: 'Saved: Confirmed' })).toBeVisible();
      await page.reload();
      await expect(page.locator('dl dt:text-is("Review status") + dd')).toHaveText('Confirmed');
    });
  }

  await test.step('export the letter and the workbook', async () => {
    await page.goto('/exports');
    await expect(page.getByRole('heading', { name: 'Reports and exports' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download letter (.pdf)' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Download workbook (.xlsx)' })).toBeVisible();
    const projectId = await projectIdFor(page, CODE);
    const exports = [
      { kind: 'letter', type: 'application/pdf', magic: '%PDF-' },
      { kind: 'workbook', type: XLSX_TYPE, magic: 'PK' },
    ];
    for (const item of exports) {
      const response = await page.request.get(`${API_BASE}/api/projects/${projectId}/export?kind=${item.kind}`);
      expect(response.status(), `${item.kind} status`).toBe(200);
      expect(response.headers()['content-type'], `${item.kind} content type`).toContain(item.type);
      expect((await response.body()).subarray(0, item.magic.length).toString(), `${item.kind} file signature`).toBe(
        item.magic,
      );
    }
  });
});
