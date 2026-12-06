// Needs @playwright/test, which is not in ui/package.json yet (playwright-core only). Not run in this lane.
import { test, expect } from '@playwright/test';

const PAGES = [
  { path: '/coverage', heading: 'Coverage certificate' },
  { path: '/accuracy', heading: 'Accuracy card' },
  { path: '/rules', heading: 'Rules' },
  { path: '/spine', heading: 'Chainage spine' },
  { path: '/unmapped', heading: 'Unmapped headers' },
];

for (const page of PAGES) {
  test(`${page.path} shows the machine-generated band`, async ({ page: p }) => {
    await p.goto(page.path);
    await expect(p.getByRole('heading', { name: page.heading })).toBeVisible();
    await expect(p.getByRole('note').first()).toContainText('MACHINE-GENERATED');
  });
}

test('six not-useful clicks demote a rule and update the queue', async ({ page }) => {
  await page.goto('/rules');
  const card = page.locator('[data-rule="SYN-UI-RULE-01"]');
  const before = await page.getByTestId('queue-counts').innerText();
  for (let i = 0; i < 6; i++) {
    await card.getByRole('button', { name: 'Not useful' }).click();
  }
  await expect(card).toHaveAttribute('data-demoted', 'true');
  await expect(page.getByTestId('queue-counts')).not.toHaveText(before);
});
