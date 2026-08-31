# Native ↔ WebView context switching

Many RN commerce apps (Foxtale's checkout is a likely example) embed a **webview** for parts of the flow. Inside a webview the native element tree is gone — you're back to DOM/CSS selectors, like web qa-loop. Appium exposes this as *contexts*.

## The pattern

```ts
export async function withWebview<T>(fn: () => Promise<T>): Promise<T> {
  const native = await driver.getContext();
  // Wait for a WEBVIEW context to appear (webviews attach async after the screen loads).
  let target: string | undefined;
  await browser.waitUntil(async () => {
    const contexts = (await driver.getContexts()) as string[];
    target = contexts.find((c) => String(c).startsWith('WEBVIEW'));
    return !!target;
  }, { timeout: 15000, timeoutMsg: 'no WEBVIEW context appeared' });
  await driver.switchContext(target!);
  try {
    return await fn();
  } finally {
    await driver.switchContext(String(native)); // always return to NATIVE_APP
  }
}
// usage: await withWebview(async () => { await $('#pay-now').click(); });
```

## How this shows up in LOCATORS.md

- A webview element's `Type` is `webview-css`; its selector cell is a normal CSS/xpath DOM selector (`#pay-now`, `input[name="cardNumber"]`), not an Appium native selector.
- The Page Object action for a `webview-css` element wraps the interaction in `withWebview(...)`.
- The failure-screen dump for a webview screen is the **webview DOM** if the run failed while in webview context (`context.txt` in the `.heal/` dir tells you which context was active) — heal it with web-style CSS ranking (`data-testid` > `id` > text), not the native ranking.

## Rules

- Never mix native and webview selectors in one cell. One element = one context.
- Always restore `NATIVE_APP` in a `finally` — a test that dies inside a webview context otherwise poisons the next test in the same session.
- If `context.txt` for a failure says `NATIVE_APP` but the element is a `webview-css` locator (or vice-versa), that's the real bug — the context switch itself failed. Report it as LOGIC_FAILURE, don't heal the selector.
