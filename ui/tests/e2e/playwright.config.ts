import { defineConfig } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const dataDir = process.env.ROADSTER_E2E_DATA_DIR ?? mkdtempSync(join(tmpdir(), 'roadster-e2e-'));
process.env.ROADSTER_E2E_DATA_DIR = dataDir;
const apiPort = process.env.ROADSTER_E2E_API_PORT ?? '18765';
const apiBase = `http://127.0.0.1:${apiPort}`;

export default defineConfig({
  testDir: '.',
  testMatch: ['smoke.spec.ts', 'workbench-core.spec.ts', 'product-pages.spec.ts', 'accuracy.spec.ts', 'route-b.spec.ts', 'route-c.spec.ts', 'route-d.spec.ts', 'route-e.spec.ts'],
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:5173', headless: true },
  webServer: [
    {
      command: `uv run roadster serve --port ${apiPort}`,
      cwd: '..',
      url: `${apiBase}/api/meta`,
      env: { ROADSTER_DATA_DIR: dataDir },
      reuseExistingServer: false,
      timeout: 120000,
    },
    {
      command: 'pnpm dev --host 127.0.0.1',
      cwd: '.',
      url: 'http://127.0.0.1:5173',
      env: { VITE_API_BASE: apiBase },
      reuseExistingServer: false,
      timeout: 120000,
    },
  ],
});
