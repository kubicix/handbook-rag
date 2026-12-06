import { defineConfig, devices } from '@playwright/test';

// A live answer can take about 60 seconds (a date flow two or three times that), the stub answers at once.
const live = process.env['E2E_LIVE'] === '1';

// The stack is started outside Playwright (Compose, profile "app"); this config only points at it.
export default defineConfig({
  testDir: 'e2e',
  timeout: live ? 240_000 : 30_000,
  expect: { timeout: live ? 200_000 : 15_000 },
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env['CI'],
  reporter: [['list']],
  use: {
    baseURL: process.env['E2E_BASE_URL'] ?? 'http://localhost:8080',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
