import { spawn } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { chromium } from 'playwright-core';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const outDir = path.join(root, 'screenshots');
const port = 4174;
const target = `http://localhost:${port}/kit`;

async function probe(url, attempts = 60) {
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try {
      const response = await fetch(url, { method: 'GET' });
      if (response.ok) return true;
    } catch {
      // server not up yet
    }
    await delay(500);
  }
  return false;
}

const server = spawn(
  process.platform === 'win32' ? 'pnpm.cmd' : 'pnpm',
  ['exec', 'vite', 'preview', '--port', String(port), '--strictPort'],
  { cwd: root, stdio: 'ignore', shell: process.platform === 'win32' },
);

let browser;
try {
  if (!(await probe(target))) {
    throw new Error(`preview server did not answer on ${target}; run "pnpm build" first`);
  }
  await mkdir(outDir, { recursive: true });
  browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 1 });
  await page.goto(target, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(outDir, 'kit.png'), fullPage: true });
  console.log(`wrote ${path.join(outDir, 'kit.png')}`);
} finally {
  if (browser) await browser.close();
  server.kill();
}
