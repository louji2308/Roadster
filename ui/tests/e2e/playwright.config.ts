import { defineConfig } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const dataDir = process.env.ROADSTER_E2E_DATA_DIR ?? mkdtempSync(join(tmpdir(), 'roadster-e2e-'));
process.env.ROADSTER_E2E_DATA_DIR = dataDir;

export default defineConfig({
  testDir: '.',
  testMatch: ['smoke.spec.ts', 'workbench-core.spec.ts'],
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:5173', headless: true },
  webServer: [
    {
      command: 'uv run roadster serve --port 18765',
      cwd: '..',
      url: 'http://127.0.0.1:18765/api/meta',
      env: { ROADSTER_DATA_DIR: dataDir },
      reuseExistingServer: false,
      timeout: 120000,
    },
    {
      command: 'pnpm dev --host 127.0.0.1',
      cwd: '.',
      url: 'http://127.0.0.1:5173',
      env: { VITE_API_BASE: 'http://127.0.0.1:18765' },
      reuseExistingServer: false,
      timeout: 120000,
    },
  ],
});
