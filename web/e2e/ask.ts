import { expect, Page } from '@playwright/test';

// Picks the collection, types the question, asks, and waits until the page shows an answer or an
// error. Returning on the error panel lets a test inspect a failed request without hanging.
export async function ask(page: Page, collectionId: string, question: string): Promise<void> {
  await page.goto('/');
  await page.getByTestId('collection-select').selectOption(collectionId);
  await page.getByTestId('question-input').fill(question);
  await page.getByTestId('ask-button').click();
  await expect(page.getByTestId('answer-kind').or(page.getByTestId('error-panel'))).toBeVisible();
}
