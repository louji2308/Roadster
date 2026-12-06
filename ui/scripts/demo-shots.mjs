import { spawn } from 'node:child_process';
import { mkdir, stat } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { chromium } from 'playwright-core';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repo = path.resolve(root, '..');
const outDir = path.resolve(process.env.DEMO_SHOTS_DIR ?? path.join(repo, 'artifacts', 'demo', 'shots'));
const dataDir = process.env.ROADSTER_DATA_DIR ?? path.join(repo, 'artifacts', 'demo', 'api-data');
const apiPort = 18766;
const uiPort = 5173;
const api = `http://127.0.0.1:${apiPort}`;
const ui = `http://127.0.0.1:${uiPort}`;
const project = 'SYN-PROJECT-01';
const shell = process.platform === 'win32';

async function probe(url, attempts = 120) {
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try {
      const response = await fetch(url);
      if (response.ok) return true;
    } catch {
      // not up yet
    }
    await delay(500);
  }
  return false;
}

const servers = [];
const stop = () => servers.forEach((child) => child.kill());

let browser;
try {
  servers.push(
    spawn('uv', ['run', 'roadster', 'serve', '--port', String(apiPort)], {
      cwd: repo,
      stdio: 'ignore',
      shell,
      env: { ...process.env, ROADSTER_DATA_DIR: dataDir },
    }),
  );
  if (!(await probe(`${api}/api/meta`))) throw new Error(`API did not answer on ${api}`);

  servers.push(
    spawn(shell ? 'pnpm.cmd' : 'pnpm', ['exec', 'vite', '--host', '127.0.0.1', '--port', String(uiPort), '--strictPort'], {
      cwd: root,
      stdio: 'ignore',
      shell,
      env: { ...process.env, VITE_API_BASE: api },
    }),
  );
  if (!(await probe(ui))) throw new Error(`UI did not answer on ${ui}`);

  const list = await (await fetch(`${api}/api/projects/${project}/findings`)).json();
  const finding =
    list.items.find((item) => item.rule_id === 'CONS-CHAINAGE-MISMATCH') ??
    list.items.find((item) => item.verdict === 'CONFLICT') ??
    list.items[0];
  if (!finding) throw new Error('no findings in the recorded run; run "roadster run --seed 0" first');

  await mkdir(outDir, { recursive: true });
  try {
    browser = await chromium.launch({ channel: 'chrome', headless: true });
  } catch {
    browser = await chromium.launch({ headless: true });
  }
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });

  const shots = [
    ['workbench', '/workbench'],
    ['finding-detail', `/findings/${encodeURIComponent(finding.id)}`],
    ['accuracy', '/accuracy'],
    ['coverage', '/coverage'],
  ];
  page.on('pageerror', (error) => console.error(`page error on ${page.url()}: ${error.message}`));
  for (const [name, route] of shots) {
    await page.goto(`${ui}${route}`, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await delay(300);
    const file = path.join(outDir, `${name}.png`);
    await page.screenshot({ path: file, fullPage: true });
    const { size } = await stat(file);
    console.log(`wrote ${file} (${size} bytes)`);
  }
} finally {
  if (browser) await browser.close();
  stop();
}
