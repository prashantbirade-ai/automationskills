# LOCATORS.md — schema reference (mobile)

`LOCATORS.md` is the single source of truth for every selector appium-qa-loop knows about. Nothing else hardcodes a raw selector — they all reference a locator **ID**. The one structural difference from web qa-loop: **two selector columns**, one per platform.

## Table

```
| ID | Screen/Flow | Element | Type | Android Selector | iOS Selector | Source | Status | Last Verified | Fails | Notes |
```

| Column | Meaning |
|---|---|
| `ID` | kebab-case, stable, human-readable (`pdp-add-to-cart`). Never renumber/reuse for a different element. |
| `Screen/Flow` | Which screen or flow (`Login`, `Product Detail`, `Checkout`). |
| `Element` | Plain-English description (`Add to Cart button on product detail`). This is what discovery re-searches for when healing. |
| `Type` | One of `accessibility-id`, `resource-id`, `predicate`, `class-chain`, `uiautomator-text`, `xpath`, `webview-css` — see `locator-strategy.md` ranking. |
| `Android Selector` | The actual WDIO selector string in backticks, usable as the sole arg to `$(...)` — e.g. `` `~add-to-cart` ``, `` `android=new UiSelector().resourceId("com.foxtale:id/addToCart")` ``, `` `//android.widget.Button[@text="Add to Cart"]` ``. For an element unique only within a repeated container, chain with ` >> ` and disambiguate a repeat with a trailing `nth=N` (see "Scoping" in `locator-strategy.md`). |
| `iOS Selector` | Same convention for iOS (`~add-to-cart`, `-ios predicate string:...`, `-ios class chain:...`). Leave `—` until an iOS source/dump exists. |
| `Source` | `code:<file>:<line>`, or `dump:<test-slug>` (a captured `.heal/<slug>/source.xml`). |
| `Status` | `VERIFIED` \| `UNVERIFIED` \| `HEALED` \| `QUEUED` \| `BROKEN`. |
| `Last Verified` | `YYYY-MM-DD` of the last run where this locator's test passed. |
| `Fails` | Consecutive fail count. Reset to 0 on pass. |
| `Notes` | Free text — `FRAGILE` flags, `testID candidate`, ambiguity, per-platform caveats. |

## React Native → selector mapping (why two columns are honest)

An RN `testID="add-to-cart"` surfaces differently per platform:
- **iOS**: becomes the `accessibilityIdentifier` → query with `~add-to-cart`.
- **Android**: modern RN maps it to the native `resource-id` → `android=new UiSelector().resourceId("add-to-cart")` (sometimes also reachable as `~add-to-cart` if `accessibilityLabel` is set). It is genuinely divergent, so keep the cells independent and heal them independently.

## Status lifecycle

Same as web qa-loop:
```
UNVERIFIED --(pass)--> VERIFIED
VERIFIED --(locator-failure)--> [heal] --(found in dump + passes)--> VERIFIED (Fails=0)
                                       --(cap hit before an attempt)--> QUEUED
                                       --(exhausts maxHealAttempts)--> BROKEN
                                       --(target NOT in captured source)--> BROKEN (cannot heal blind)
HEALED --(next run passes)--> VERIFIED
QUEUED --(next run, retried first)--> [heal] ...
BROKEN --(human fixes, or a fresh discovery pass)--> VERIFIED
```

`BROKEN` rows are skipped in later runs (reported "still broken, needs a human") until a human edits the row or `/appium-qa-loop locators` is run for that ID. `QUEUED` rows are always retried first next run.

## Change History (append-only, below the table)

```
### <YYYY-MM-DD HH:MM> — <locator-id> [android|ios] <HEALED|BROKEN>
- Old: `<old selector>` (<why it broke, if known>)
- New: `<new selector>`               # omit if BROKEN
- Found via: dump:<test-slug> | code:<file>:<line>
- Trigger: <e.g. "3 consecutive no-such-element failures">
```
Note the `[android|ios]` tag — a heal is always platform-specific. Never delete or edit a past entry.
