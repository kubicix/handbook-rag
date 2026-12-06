import { expect, test } from '@playwright/test';
import { ask } from './ask';

test('ambiguous question, choose promotion review, source opens', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('sample-chip').filter({ hasText: 'Promosyon ne zaman?' }).click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Needs clarification');
  await page.getByTestId('clarify-option').filter({ hasText: /Terfi/ }).click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Answer with source');
  await expect(page.getByTestId('answer-text')).toContainText(/nisan/i);
  await expect(page.getByTestId('question-input')).toHaveValue('Promosyon ne zaman?');
  await page.getByTestId('citation').first().click();
  await expect(page.getByTestId('clause-active')).toContainText('Terfi değerlendirmeleri');
});

test('personal leave balance: no day count, payroll source, English original', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('sample-chip').filter({ hasText: 'Bugün kaç gün iznim kaldı?' }).click();
  await expect(page.getByTestId('collection-select')).toHaveValue('clef');
  await expect(page.getByTestId('answer-kind')).toHaveText('Personal record needed');
  await expect(page.getByTestId('answer-text')).not.toContainText(/\d+\s*gün/);
  await page.getByTestId('citation').first().click();
  await page.getByTestId('lang-toggle').click();
  await expect(page.getByTestId('clause-active')).toContainText('payroll system');
});

test('versioned question asks for a date and applies it', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Eğitim desteğinde yıllık üst sınır ne kadar?');
  await page.getByTestId('clarify-date').fill('2025-12-31');
  await page.getByTestId('clarify-date-submit').click();
  await expect(page.getByTestId('answer-text')).toContainText('6.000');
  await expect(page.getByTestId('answer-text')).not.toContainText('9.000');
});

test('compare shows three methods with three rows each', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await page.getByTestId('compare-toggle').click();
  await expect(page.getByTestId('compare-column')).toHaveCount(3);
  await expect(page.locator('[data-method="hybrid"] [data-testid="compare-row"]')).toHaveCount(3);
  await expect(page.locator('[data-method="hybrid"] [data-cited="true"]')).toHaveCount(1);
});

test('a failed request keeps the question and retry succeeds', async ({ page }) => {
  let first = true;
  await page.route('**/api/ask', route => (first ? ((first = false), route.abort()) : route.continue()));
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await expect(page.getByTestId('error-panel')).toBeVisible();
  await expect(page.getByTestId('question-input')).toHaveValue('Maaş bordromu nereden indirebilirim?');
  await page.getByTestId('retry-button').click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Answer with source');
});

test('no horizontal scroll at 375 px', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
