import { expect, Page, test } from '@playwright/test';
import * as path from 'node:path';
import { ask } from './ask';

// Runs against the live stack only: `E2E_LIVE=1 npx playwright test e2e/screenshots.spec.ts`
// (see scripts/screenshots.sh). The stub stack would produce scripted answers, not real ones.
test.skip(process.env['E2E_LIVE'] !== '1', 'set E2E_LIVE=1 to capture screenshots against the live stack');

test.use({ viewport: { width: 1280, height: 800 } });
test.describe.configure({ mode: 'serial' });

const IMG_DIR = path.resolve(__dirname, '../../docs/img');

async function save(page: Page, name: string, fullPage = true): Promise<void> {
  await expect(page.getByTestId('stub-badge')).toHaveCount(0);
  await page.screenshot({ path: path.join(IMG_DIR, name), fullPage });
}

test('ask-answer.png', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await expect(page.getByTestId('answer-kind')).toHaveText('Answer with source');
  await save(page, 'ask-answer.png');
});

test('clarify.png', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('sample-chip').filter({ hasText: 'Promosyon ne zaman?' }).click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Needs clarification');
  await expect(page.getByTestId('clarify-option').first()).toBeVisible();
  await save(page, 'clarify.png');
});

test('date-clarify.png', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Eğitim desteğinde yıllık üst sınır ne kadar?');
  await expect(page.getByTestId('clarify-date')).toBeVisible();
  await save(page, 'date-clarify.png');
});

test('source-drawer.png', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await expect(page.getByTestId('answer-kind')).toHaveText('Answer with source');
  await page.getByTestId('citation').first().click();
  await expect(page.getByTestId('clause-active')).toBeVisible();
  await save(page, 'source-drawer.png', false);
});

test('compare.png', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await expect(page.getByTestId('answer-kind')).toBeVisible();
  await page.getByTestId('compare-toggle').click();
  await expect(page.getByTestId('compare-column')).toHaveCount(3);
  await expect(page.getByTestId('compare-row').first()).toBeVisible();
  await save(page, 'compare.png');
});

test('personal-record.png', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('sample-chip').filter({ hasText: 'Bugün kaç gün iznim kaldı?' }).click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Personal record needed');
  await save(page, 'personal-record.png');
});
