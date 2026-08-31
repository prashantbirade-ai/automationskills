# POM Patterns Reference

## Auth Setup (storageState)
```ts
// auth.setup.ts
import { test as setup } from '@playwright/test';

setup('authenticate', async ({ page }) => {
  await page.goto('/login');
  await page.fill('[name=email]', process.env.TEST_EMAIL!);
  await page.fill('[name=password]', process.env.TEST_PASSWORD!);
  await page.click('button[type=submit]');
  await page.waitForURL('/dashboard');
  await page.context().storageState({ path: 'playwright/.auth/user.json' });
});
```

## Component Object (reusable UI pieces)
```ts
// components/ToastComponent.ts
export class ToastComponent {
  constructor(private page: Page) {}
  async expectSuccess(msg: string) {
    await expect(this.page.getByRole('alert')).toContainText(msg);
  }
}
```

## Fixture-based POM
```ts
// fixtures.ts
import { test as base } from '@playwright/test';
import { CartPage } from './pages/CartPage';

export const test = base.extend<{ cartPage: CartPage }>({
  cartPage: async ({ page }, use) => {
    await use(new CartPage(page));
  },
});
```

## Data-Driven Tests (from CSV/array)
```ts
const offerCases = [
  { sku: 'SKU001', qty: 2, expectedDiscount: '₹200' },
  { sku: 'SKU002', qty: 3, expectedDiscount: '₹300' },
];

for (const tc of offerCases) {
  test(`BXGY discount for ${tc.sku}`, async ({ page }) => {
    // use tc.sku, tc.qty, tc.expectedDiscount
  });
}
```
