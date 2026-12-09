import { defineConfig } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const repoRoot = fileURLToPath(new URL('../../../', import.meta.url));
const uiRoot = fileURLToPath(new URL('../../', import.meta.url));
const dataDir = process.env.ROADSTER_E2E_DATA_DIR ?? mkdtempSync(join(tmpdir(), 'roadster-e2e-'));
process.env.ROADSTER_E2E_DATA_DIR = dataDir;
const apiPort = process.env.ROADSTER_E2E_API_PORT ?? '18765';
const apiBase = `http://127.0.0.1:${apiPort}`;
process.env.ROADSTER_E2E_API_BASE = apiBase;
const uiPort = process.env.ROADSTER_E2E_UI_PORT ?? '5173';
const uiBase = `http://127.0.0.1:${uiPort}`;

export default defineConfig({
  testDir: fileURLToPath(new URL('.', import.meta.url)),
  testMatch: [
    'route-a.spec.ts', 'route-b.spec.ts', 'route-c.spec.ts', 'route-d.spec.ts', 'route-e.spec.ts', 'route-f.spec.ts', 'route-g.spec.ts',
    'path.spec.ts', 'screens.spec.ts',
  ],
  workers: 1,
  use: { baseURL: uiBase, headless: true },
  webServer: [
    {
      command: `uv run roadster serve --port ${apiPort}`,
      cwd: repoRoot,
      url: `${apiBase}/api/meta`,
      env: { ROADSTER_DATA_DIR: dataDir },
      reuseExistingServer: false,
      timeout: 120000,
    },
    {
      command: `pnpm dev --host 127.0.0.1 --port ${uiPort} --strictPort`,
      cwd: uiRoot,
      url: uiBase,
      env: { VITE_API_BASE: apiBase },
      reuseExistingServer: false,
      timeout: 120000,
    },
  ],
});
