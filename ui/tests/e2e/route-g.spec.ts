import { expect, test, type APIRequestContext, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

// A workspace created in the UI. Real API, no mocks. Only synthetic packages are used.
const apiBase = `http://127.0.0.1:${process.env.ROADSTER_E2E_API_PORT ?? '18765'}`;
const CODE = 'NP-E2E-07';
const REFUSED_CODE = 'NP-E2E-08';
const UPLOAD_CODE = 'NP-ZIP-07';
const DEMO_TOKENS = [/DEMO-A/, /SYN-DPR-001/, /SYN-PROJECT-01/, /REV 02/, /Revision 02/, /EASTBANK/i];
const WORKSPACE_PAGES = ['/workbench', '/coverage', '/spine', '/unmapped', '/exports', '/accuracy'];
// Zips are built from the committed synthetic seed at test time; no archive is committed.
const PACKAGE_SCRIPT = [
  'import pathlib, sys, zipfile',
  'seed, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])',
  'with zipfile.ZipFile(out / "package.zip", "w", zipfile.ZIP_DEFLATED) as archive:',
  '    for path in sorted(seed.rglob("*")):',
  '        if path.is_file():',
  '            archive.write(path, path.relative_to(seed).as_posix())',
  'with zipfile.ZipFile(out / "traversal.zip", "w") as archive:',
  '    archive.writestr("../escape.pdf", b"x")',
].join('\n');

interface ApiFinding {
  id: string;
  rule_id: string;
  values: { claim_id: string }[];
}

function buildPackages(): { good: string; traversal: string } {
  const repoRoot = resolve(process.cwd(), '..');
  const dir = mkdtempSync(join(tmpdir(), 'roadster-zip-'));
  execFileSync('uv', ['run', 'python', '-c', PACKAGE_SCRIPT, join(repoRoot, 'fixtures', 'synthetic', 'seed-0'), dir], {
    cwd: repoRoot,
    stdio: 'pipe',
  });
  return { good: join(dir, 'package.zip'), traversal: join(dir, 'traversal.zip') };
}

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

test('a new workspace with an empty folder fails with the real reason and its screens show no demo data', async ({ page, request }) => {
  test.setTimeout(120_000);
  const emptyFolder = mkdtempSync(join(tmpdir(), 'roadster-new-package-'));
  const missingFolder = join(emptyFolder, 'missing');

  await createWorkspace(page, CODE);
  await expect(page.getByLabel('Use synthetic package')).toBeChecked();
  await page.getByLabel('Use synthetic package').uncheck();
  await page.getByRole('textbox', { name: 'Local folder path' }).fill(missingFolder);
  await page.getByRole('button', { name: /Continue/ }).click();

  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await expectNoDemoCopy(page);
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();
  await expect(page.getByRole('alert')).toContainText('PATH_NOT_FOUND');

  await page.getByRole('button', { name: /Back/ }).click();
  await page.getByRole('textbox', { name: 'Local folder path' }).fill(emptyFolder);
  await page.getByRole('button', { name: /Continue/ }).click();
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();

  await expect(page.getByRole('region', { name: 'Run paused' })).toBeVisible();
  await expect(page.getByText('the folder holds no files')).toBeVisible();
  await expectNoDemoCopy(page);

  const id = await projectIdFor(request, CODE);
  const findings = await request.get(`${apiBase}/api/projects/${id}/findings`);
  expect(findings.status()).toBe(409);
  expect((await findings.json()).code).toBe('NOT_RUN');

  for (const path of WORKSPACE_PAGES) {
    await page.goto(path);
    await expect(page.locator('main').getByText('Not run', { exact: true }).first(), path).toBeVisible();
    await expectNoDemoCopy(page);
  }

  await page.goto('/dashboard');
  await expectNoDemoCopy(page);
});

test('a zip the server refuses is named by its reason; a good zip is then listed for review and not run', async ({ page, request }) => {
  const packages = buildPackages();
  await createWorkspace(page, REFUSED_CODE);
  await page.getByLabel('Use synthetic package').uncheck();

  await page.getByLabel('Zip package').setInputFiles(packages.traversal);
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('alert')).toContainText('ZIP_PATH_TRAVERSAL');

  await page.getByLabel('Zip package').setInputFiles(packages.good);
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await expect(page.getByText(/files listed · \d+ readable · \d+ not read/)).toBeVisible();
  await expectNoDemoCopy(page);

  const id = await projectIdFor(request, REFUSED_CODE);
  const findings = await request.get(`${apiBase}/api/projects/${id}/findings`);
  expect(findings.status()).toBe(409);
  expect((await findings.json()).code).toBe('NOT_RUN');
  for (const path of WORKSPACE_PAGES) {
    await page.goto(path);
    await expect(page.locator('main').getByText('Not run', { exact: true }).first(), path).toBeVisible();
    await expectNoDemoCopy(page);
  }
});

test('a synthetic DPR zip is uploaded and read; its findings, coverage, evidence page and both exports come from that workspace', async ({ page, request }) => {
  test.setTimeout(360_000);
  const packages = buildPackages();

  await createWorkspace(page, UPLOAD_CODE);
  await page.getByLabel('Use synthetic package').uncheck();
  await page.getByLabel('Zip package').setInputFiles(packages.good);
  await page.getByRole('button', { name: /Continue/ }).click();

  await expect(page.getByRole('region', { name: /Review/ })).toBeVisible();
  await page.getByLabel('I understand observations are for officer review.').check();
  await page.getByRole('button', { name: /Start reading/ }).click();

  await expect(page.getByRole('region', { name: 'Processing DPR' })).toBeVisible();
  await expect(page.getByRole('link', { name: /View completed run/ })).toBeVisible({ timeout: 300_000 });

  const id = await projectIdFor(request, UPLOAD_CODE);
  const findingsBody = (await (await request.get(`${apiBase}/api/projects/${id}/findings`)).json()) as {
    items: ApiFinding[];
    total: number;
  };
  expect(findingsBody.total).toBeGreaterThan(0);
  const coverage = (await (await request.get(`${apiBase}/api/projects/${id}/coverage`)).json()) as {
    records: { rule_id: string }[];
  };
  expect(coverage.records.length).toBeGreaterThan(0);

  await page.goto('/workbench');
  await expect(page.getByRole('link', { name: /Open finding/ }).first()).toBeVisible();
  const pageSize = 5;
  await expect(page.getByRole('link', { name: /Open finding/ })).toHaveCount(Math.min(pageSize, findingsBody.total));
  await expect(page.getByText(`Page 1 of ${Math.ceil(findingsBody.total / pageSize)}`)).toBeVisible();
  await expectNoDemoCopy(page);

  await page.goto('/coverage');
  await expect(page.getByText(coverage.records[0].rule_id).first()).toBeVisible();
  await expectNoDemoCopy(page);

  let evidenceFinding: ApiFinding | null = null;
  for (const finding of findingsBody.items) {
    for (const value of finding.values) {
      const crop = await request.get(`${apiBase}/api/evidence/${encodeURIComponent(value.claim_id)}/crop`);
      if (crop.status() === 200) {
        evidenceFinding = finding;
        break;
      }
    }
    if (evidenceFinding) break;
  }
  expect(evidenceFinding, 'a finding with a renderable evidence page').not.toBeNull();

  await page.goto(`/findings/${encodeURIComponent(evidenceFinding!.id)}`);
  const image = page.getByRole('img', { name: /Cited page region/ }).first();
  await expect(image).toBeVisible();
  await expect.poll(() => image.evaluate((element) => (element as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);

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
