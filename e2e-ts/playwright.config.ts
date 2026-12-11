import { defineConfig } from '@playwright/test';
import path from 'path';

const port = process.env.E2E_API_PORT || '8123';
const baseURL = `http://localhost:${port}`;
const repoRoot = path.resolve(__dirname, '..');
const pythonBin = path.join(repoRoot, '.venv', 'bin', 'python');

export default defineConfig({
  testDir: './tests',
  reporter: 'list',
  timeout: 30_000,
  // Tests share the app's in-memory store and reset it in beforeEach —
  // parallel workers would race, so run serially.
  workers: 1,
  use: {
    baseURL,
  },
  webServer: {
    command: `${pythonBin} -m uvicorn app.main:app --port ${port}`,
    cwd: repoRoot,
    url: `${baseURL}/docs`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
