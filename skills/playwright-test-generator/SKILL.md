---
name: playwright-test-generator
description: >
  Generates production-ready Playwright E2E test files (.spec.ts) with full Page Object Model (POM)
  structure from multiple input types: feature descriptions, user stories, existing test cases,
  API specs, Jira tickets, or existing Playwright spec files. Always use this skill when the user
  asks to write, generate, create, scaffold, or expand Playwright tests — even if they just paste
  a feature description or say "write tests for this". Also use when the user wants to convert
  test cases (manual, spreadsheet, or text) into Playwright automation code. Especially suited
  for e-commerce QA workflows involving cart, checkout, auth, and promo logic.
author: Prashant Birade
---

# Playwright Test Generator Skill

Generates full `.spec.ts` Playwright test files with **Page Object Model (POM)** structure
from any of the following inputs:

- Feature description / user story
- Existing manual test cases (text, table, or spreadsheet format)
- API spec or Jira ticket description
- Existing Playwright `.spec.ts` file (to expand, refactor, or add edge cases)

---

## Output Structure

Always produce **two files** per feature/module:

### 1. `pages/<FeatureName>Page.ts` — Page Object
```ts
import { Page, Locator } from '@playwright/test';

export class CheckoutPage {
  readonly page: Page;
  readonly placeOrderBtn: Locator;

  constructor(page: Page) {
    this.page = page;
    this.placeOrderBtn = page.getByRole('button', { name: 'Place Order' });
  }

  async placeOrder() {
    await this.placeOrderBtn.click();
  }
}
```

### 2. `tests/<featureName>.spec.ts` — Spec File
```ts
import { test, expect } from '@playwright/test';
import { CheckoutPage } from '../pages/CheckoutPage';

test.describe('Checkout - Payment Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/checkout');
  });

  test('TC_001 | should complete order with COD', async ({ page }) => {
    const checkout = new CheckoutPage(page);
    await checkout.selectPaymentMethod('COD');
    await checkout.placeOrder();
    await expect(page.getByText('Order Confirmed')).toBeVisible();
  });
});
```

---

## Naming Conventions

| Item | Convention | Example |
|---|---|---|
| Spec file | `camelCase.spec.ts` | `cartTierPricing.spec.ts` |
| Page class | `PascalCasePage.ts` | `CartPage.ts` |
| Test ID | `TC_XXX \| description` | `TC_012 \| should apply BXGY discount` |
| describe block | `Module - Sub-feature` | `Cart - BXGY Offer Logic` |
| Locators | `getByRole` > `getByTestId` > `getByText` | prefer semantic locators |

---

## Test Case Generation Rules

### From Feature Description / User Story
1. Extract: happy path, negative cases, boundary values, edge cases
2. Identify: pre-conditions, test data requirements, expected assertions
3. Generate at minimum: 1 happy path + 2 negative + 1 edge case per scenario
4. Add `test.skip` with `// TODO:` for cases needing real test data

### From Existing Manual Test Cases
1. Map each row/case to a `test()` block
2. Preserve the original TC ID in test title (e.g., `TC_045`)
3. Convert "Steps" → sequential await actions
4. Convert "Expected Result" → `expect()` assertions

### From API Spec / Jira Ticket
1. Parse acceptance criteria as test scenarios
2. For API-heavy features, include `request` fixture calls where relevant
3. Tag tests with `@api` or `@ui` using `test.tag`

### From Existing Spec File (Expand/Refactor)
1. Identify missing: negative cases, boundary inputs, async race conditions
2. Extract repeated setup into `test.beforeEach` or fixtures
3. Move inline locators to POM if not already done
4. Flag flaky patterns (e.g., `waitForTimeout`) with `// FLAKY: replace with waitFor`

---

## E-commerce Specific Patterns

### Cart / Offer Logic
```ts
// Always verify: original price, discount applied, final total
await expect(cartPage.originalPrice).toHaveText('₹1,000');
await expect(cartPage.discountLine).toContainText('BXGY');
await expect(cartPage.finalTotal).toHaveText('₹500');
```

### UTM / Promo Code Priority
```ts
// Test UTM param passing
await page.goto('/cart?utm_source=email&utm_campaign=SAVE20');
// Then verify which offer takes priority
```

### Auth / Login
```ts
// Use storageState for logged-in session reuse
test.use({ storageState: 'playwright/.auth/user.json' });
```

---

## Fixtures & Config Hints

Include a comment block at top of spec file indicating required config:
```ts
// playwright.config.ts: baseURL should be set
// Test data: requires product SKU with active BXGY offer
// Auth: run `npx playwright test auth.setup.ts` first if login required
```

---

## Output Checklist (verify before returning)

- [ ] POM file has constructor + all used locators
- [ ] Spec file imports POM correctly
- [ ] Every test has a unique TC ID in title
- [ ] `expect()` assertions are present in every test
- [ ] `test.describe` label matches module/feature
- [ ] No hardcoded waits (`waitForTimeout`) — use `waitFor` conditions
- [ ] Pre-conditions noted in comments if test data is needed
- [ ] Edge cases and negative tests included, not just happy path

---

## Reference Files

- `references/pom-patterns.md` — Advanced POM patterns (fixtures, component objects, auth setup)
- `references/ecommerce-selectors.md` — Common e-commerce locator strategies

Read these only when the user's request involves complex fixture setup or the feature is
one of the e-commerce modules (cart, checkout, login, promo).
