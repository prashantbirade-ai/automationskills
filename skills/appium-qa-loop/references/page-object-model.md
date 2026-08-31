# Page Object Model convention (WebdriverIO)

Spec files never call `$(...)` or a raw selector — they call methods on a Page Object. One class per distinct `Screen/Flow` in `LOCATORS.md`, at `qa-loop-out/pages/<slug>.page.ts`.

## File / class naming

- `Login` → `pages/login.page.ts`, `class LoginPage`
- `Product Detail` → `pages/product-detail.page.ts`, `class ProductDetailPage`

## Class shape

```ts
import { element } from '../selectors.generated';
import { scrollTo, longPress } from './helpers'; // only if the screen needs gestures

export class ProductDetailPage {
  // Raw getter for every locator on this screen - ALWAYS generated, so specs can
  // do a custom assertion the canned action doesn't cover.
  get addToCart() { return element('pdp-add-to-cart'); }
  get title() { return element('pdp-title'); }

  // Semantic action per element role (from the Element/Type columns).
  async tapAddToCart() { await this.addToCart.waitForDisplayed(); await this.addToCart.click(); }
  async getTitle() { return this.title.getText(); }
}
```

Only the Page Object imports `element` from `../selectors.generated`. Nothing else should.

## Method generation rules (per LOCATORS.md row on this screen)

- Always generate the raw getter `get <camelCaseId>()` returning `element('<id>')`.
- Plus one semantic action from the described role:
  - input / field / textbox → `async set<Name>(v: string) { await this.<getter>.setValue(v); }`
  - button / link / tappable → `async tap<Name>() { await this.<getter>.waitForDisplayed(); await this.<getter>.click(); }`
  - checkbox / toggle / switch → `async toggle<Name>() { await this.<getter>.click(); }`
  - static text/label used only for assertions → getter only.
- Every tap/set action `waitForDisplayed()` first — mobile renders async; this is the WDIO equivalent of Playwright auto-wait and prevents most false LOCATOR_FAILUREs. **Never use `driver.pause(ms)` as a wait** — flag any you see.
- Name derivation: PascalCase the description, stripping filler ("the", "a", "on", "button", "input") and the screen name (the class already carries it) — "Add to Cart button on product detail" → `AddToCart`.
- If a step is a gesture ("scroll until X visible"), the action calls a helper from `references/gestures.md` (copied into `pages/helpers.ts`) rather than a bare click.
- If the element is a `webview-css` Type, wrap the action in a context switch per `references/webview-context.md`.

## Spec files use the Page Object, never `$()` directly

```ts
import { ProductDetailPage } from '../pages/product-detail.page';
import { expect } from '@wdio/globals';

describe('Product Detail', () => {
  it('adds to cart [@smoke]', async () => {
    const pdp = new ProductDetailPage();
    await pdp.tapAddToCart();
    await expect(pdp.title).toBeDisplayed();
  });
});
```

The `[@smoke]` suffix in the title is what `--mochaOpts.grep @smoke` matches. For an assertion the canned actions don't cover, use the raw getter directly: `await expect(pdp.addToCart).toBeDisplayed();`.

## Why healing stays bounded to LOCATORS.md

A heal changes `LOCATORS.md` → regenerates `selectors.generated.ts` → the getters resolve to the new selector next run. Neither Page Object bodies nor specs are ever edited for a locator fix — POM sits on top of the `LOCATORS.md → selectors.generated.ts` chain.
