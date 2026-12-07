import { expect, test, type APIRequestContext, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

// A workspace created in the UI reads only its own package. Real API, no mocks, no sample data.
const apiBase = `http://127.0.0.1:${process.env.ROADSTER_E2E_API_PORT ?? '18765'}`;
const DEMO_TOKENS = [/DEMO-A/, /SYN-DPR-001/, /SYN-PROJECT-01/, /REV 02/, /Revision 02/, /EASTBANK/i];
const WORKSPACE_PAGES = ['/workbench', '/coverage', '/spine', '/unmapped', '/exports', '/accuracy'];
const RUN_TIMEOUT = 150000;

interface Packages {
  good: string;
  traversal: string;
  dir: string;
}

// Zips are built here from the committed synthetic seed; nothing is committed as an archive.
function buildPackages(): Packages {
  const dir = mkdtempSync(join(tmpdir(), 'roadster-e2e-packages-'));
  const repo = resolve(process.cwd(), '..');
  const script = [
    'import pathlib, sys, zipfile',
    'seed, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])',
    'with zipfile.ZipFile(out / "package.zip", "w", zipfile.ZIP_DEFLATED) as archive:',
    '    for path in sorted(seed.rglob("*")):',
    '        if path.is_file():',
    '            archive.write(path, path.relative_to(seed).as_posix())',
    'with zipfile.ZipFile(out / "traversal.zip", "w") as archive:',
    '    archive.writestr("../escape.pdf", b"x")',
  ].join('\n');
  execFileSync('uv', ['run', 'python', '-c', script, join(repo, 'fixtures', 'synthetic', 'seed-0'), dir], {
    cwd: repo,
    stdio: 'pipe',
  });
  return { good: join(dir, 'package.zip'), traversal: join(dir, 'traversal.zip'), dir };
}

const PACKAGES = buildPackages();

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

async function createWorkspace(page: Page, code: string) {
  await page.goto('/intake');
  await page.getByLabel('Project code').fill(code);
  await page.getByLabel('Design chainage').fill('12+000 - 41+500');
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('region', { name: /Add package/ })).toBeVisible();
}

test('a zip the server refuses is named by its reason, and a missing folder is refused', async ({ page, request }) => {
  const code = 'NP-E2E-07';
  await createWorkspace(page, code);
  await expect(page.getByLabel('Use synthetic package')).toBeChecked();
  await page.getByLabel('Use synthetic package').uncheck();

  await page.getByLabel('Zip package').setInputFiles(PACKAGES.traversal);
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('alert')).toContainText('ZIP_PATH_TRAVERSAL');

  await page.getByLabel('Zip package').setInputFiles(PACKAGES.good);
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await expect(page.getByText(/files listed · \d+ readable · \d+ not read/)).toBeVisible();
  await expectNoDemoCopy(page);

  const id = await projectIdFor(request, code);
  const findings = await request.get(`${apiBase}/api/projects/${id}/findings`);
  expect(findings.status()).toBe(409);
  expect((await findings.json()).code).toBe('NOT_RUN');
  for (const path of WORKSPACE_PAGES) {
    await page.goto(path);
    await expect(page.locator('main').getByText('Not run', { exact: true }).first(), path).toBeVisible();
    await expectNoDemoCopy(page);
  }
});

test('a folder path that does not exist is refused by name at the start of the reading', async ({ page }) => {
  await createWorkspace(page, 'NP-E2E-08');
  await page.getByLabel('Use synthetic package').uncheck();
  await page.getByRole('radio', { name: 'Local folder path' }).check();
  await page.getByRole('textbox', { name: 'Local folder path' }).fill(join(mkdtempSync(join(tmpdir(), 'roadster-e2e-missing-')), 'missing'));
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();
  await expect(page.getByRole('alert')).toContainText('PATH_NOT_FOUND');
});

test('an uploaded zip is read by the real run, and its findings, crop and exports come from that workspace', async ({ page, request }) => {
  test.setTimeout(RUN_TIMEOUT + 60000);
  const code = 'NP-E2E-09';
  await createWorkspace(page, code);
  await page.getByLabel('Use synthetic package').uncheck();
  await page.getByLabel('Zip package').setInputFiles(PACKAGES.good);
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();
  await expect(page.getByRole('link', { name: /View completed run/ })).toBeVisible({ timeout: RUN_TIMEOUT });

  const id = await projectIdFor(request, code);
  const listed = (await (await request.get(`${apiBase}/api/projects/${id}/findings`)).json()) as { items: { id: string; values: { claim_id: string }[] }[] };
  expect(listed.items.length).toBeGreaterThan(0);
  const finding = listed.items[0];
  expect(finding.id).toContain('~');

  await page.goto(`/findings/${encodeURIComponent(finding.id)}?view=evidence`);
  await expect(
    page.getByRole('img', { name: /Source page crop/ }).or(page.getByRole('status').filter({ hasText: 'Crop not shown.' })),
  ).toBeVisible({ timeout: 30000 });

  await page.goto('/exports');
  const letter = page.getByLabel('Download letter (.pdf)');
  const workbook = page.getByLabel('Download workbook (.xlsx)');
  await expect(letter).toBeVisible();
  const letterDownload = page.waitForEvent('download');
  await letter.click();
  const letterFile = readFileSync(await (await letterDownload).path());
  expect(letterFile.subarray(0, 5).toString('latin1')).toBe('%PDF-');
  const workbookDownload = page.waitForEvent('download');
  await workbook.click();
  const workbookFile = readFileSync(await (await workbookDownload).path());
  expect(workbookFile.subarray(0, 2).toString('latin1')).toBe('PK');
  await expectNoDemoCopy(page);
});

test('the intake identify step shows no demo workspace before one is created', async ({ page }) => {
  await page.goto('/intake');
  await expect(page.getByLabel('Project code')).toBeVisible();
  await expectNoDemoCopy(page);
});
