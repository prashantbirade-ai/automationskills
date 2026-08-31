# Locator discovery & ranking strategy (Appium / React Native)

Used whenever the skill needs to find or re-find (heal) a selector for an element like "Add to Cart button on product detail". There is **no** `role`/`getByRole` and **no** CSS on native screens — the tiers below are mobile-specific.

## Ranking (highest confidence first)

1. **accessibility-id** (`~foo`) — from RN `testID` / native `accessibilityIdentifier` / `accessibilityLabel`. Most stable, cross-platform. Prefer always.
2. **resource-id** (Android: `android=new UiSelector().resourceId("...")` or `id=...`) — stable if not auto-generated. iOS has no resource-id.
3. **predicate on a stable attribute** (iOS: `-ios predicate string:name == "add-to-cart"`; Android by content-desc via UiSelector.description) — stable-ish.
4. **text** (`android=new UiSelector().text("Add to Cart")`, iOS predicate on `label`) — fragile for i18n/dynamic copy. Flag `FRAGILE`.
5. **class chain** (iOS `-ios class chain:**/XCUIElementTypeButton[...]`) — last resort. Flag `FRAGILE`.
6. **xpath** (`//android.widget.Button[@text="..."]`) — last resort only. Always flag `FRAGILE` **and** add a `testID candidate` note so the report can nudge the RN team.

Never pick a lower tier when a higher one is available for the same element, even if the lower one "also works."

## App-source discovery (try first — cheap, no device)

1. `grep -rn` the app source (skip `node_modules`, `android/build`, `ios/build`, `Pods`) for `testID=` (RN), `accessibilityIdentifier` / `accessibilityLabel` (native), or Android `android:id/`resource ids, filtered by keywords from the element description.
2. For RN JSX/TSX, read the surrounding component: nearby text, the screen file's name/path, props — to judge a real match vs a false positive (two "submit" buttons).
3. If several candidates tie, prefer the one whose file path matches the Screen/Flow.
4. Record `code:<file>:<line>` in `Source`. For an RN `testID`, write the **Android** cell as `resource-id` and the **iOS** cell as `~testID` (accessibility-id) per the RN mapping in `locators-schema.md`.

## Dump discovery (fallback, and the only source during a heal)

There is no "live URL" to crawl. The fallback is a captured page-source dump — `qa-loop-out/.heal/<test-slug>/source.xml` — written by the run's `afterTest` hook at the moment a test failed (plus `screenshot.png` and `context.txt`).

1. Read `source.xml` — it's the full XML element tree of the screen where the test was at failure.
2. Search it for the described element by `content-desc` / `resource-id` / `text` (Android) or `name` / `label` (iOS) attributes.
3. Build the selector applying the ranking above. Record `dump:<test-slug>` in `Source`.
4. **If the element is not in this tree**, do not guess and do not fall to a random xpath — the test was on the wrong screen (an earlier navigation broke). Mark `BROKEN`, Note: "not present in captured failure-screen source — needs human or a fresh discovery pass."

## Discovery order

- **First-time discovery (Step 3):** app-source first; use a dump only if one already exists for a relevant screen.
- **Heal (Step 5):** dump-only. A previously-recorded selector just failed, so re-grepping the same source that produced it would reproduce the stale answer — read the fresh failure-screen dump instead.

## Confidence bar & scoping

- Only write a selector if reasonably confident it's the right, unique element. If ambiguous after discovery, write `UNVERIFIED` + a Note — a wrong guess silently corrupts the source of truth.
- Uniqueness within a repeated container (a product tile in a list, a cart row): don't drop to a fragile tier to force uniqueness. Scope with ` >> ` — a unique container selector, then the element's own selector: `` `~cart-row-widget >> ~remove` ``. `sync-selectors.js` resolves each ` >> ` segment as `.$(...)` on the previous element. Only if genuinely indistinguishable except by position, append `nth=N` and flag `FRAGILE`.
