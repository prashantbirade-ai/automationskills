# Gestures (no web equivalent)

Native apps need scroll/swipe/long-press that browsers don't. Step 4 copies these into `qa-loop-out/pages/helpers.ts` and Page Object actions call them. All are WDIO + Appium (Android UiAutomator2 shown; iOS notes inline).

## Scroll an element into view before interacting

Prefer Android's native scrollable container over a blind swipe — it stops when the element appears and won't overscroll:

```ts
// Android: UiScrollable scrolls until a resource-id/text/desc is on screen.
export async function scrollToAndroid(uiSelectorInner: string) {
  const scrollable =
    'new UiScrollable(new UiSelector().scrollable(true).instance(0))' +
    `.scrollIntoView(${uiSelectorInner})`;
  return $(`android=${scrollable}`);
}
// usage: await (await scrollToAndroid('new UiSelector().description("add-to-cart")')).click();
```

For a cross-platform fallback (and iOS), use W3C actions / `mobile: scrollGesture`:

```ts
export async function scrollUntilVisible(el: WebdriverIO.Element, maxSwipes = 8) {
  for (let i = 0; i < maxSwipes; i++) {
    if (await el.isDisplayed().catch(() => false)) return el;
    const { width, height } = await driver.getWindowSize();
    await driver.performActions([{
      type: 'pointer', id: 'finger1', parameters: { pointerType: 'touch' },
      actions: [
        { type: 'pointerMove', duration: 0, x: Math.round(width / 2), y: Math.round(height * 0.7) },
        { type: 'pointerDown', button: 0 },
        { type: 'pointerMove', duration: 300, x: Math.round(width / 2), y: Math.round(height * 0.3) },
        { type: 'pointerUp', button: 0 },
      ],
    }]);
    await driver.releaseActions();
  }
  return el;
}
```

## Long-press

```ts
export async function longPress(el: WebdriverIO.Element, ms = 1000) {
  await driver.performActions([{
    type: 'pointer', id: 'finger1', parameters: { pointerType: 'touch' },
    actions: [
      { type: 'pointerMove', duration: 0, origin: el },
      { type: 'pointerDown', button: 0 },
      { type: 'pause', duration: ms },
      { type: 'pointerUp', button: 0 },
    ],
  }]);
  await driver.releaseActions();
}
```

## Pull to refresh

A downward swipe from near the top — same `performActions` shape as `scrollUntilVisible` but start high (`y = height*0.25`) and end low (`y = height*0.6`).

## Rules

- A gesture is never a locator — it's how you reach one. It never goes in `LOCATORS.md`.
- Always `waitForDisplayed()` after a scroll settles, before clicking — don't chain a click straight onto a scroll result.
- If a scroll can't reveal the element within `maxSwipes`, that's a genuine failure (not a locator to heal) — let it surface as a LOGIC_FAILURE, it usually means the element/content isn't there.
