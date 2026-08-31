# Failure classification & the snapshot self-heal loop (Appium)

Every WDIO/Appium failure must be classified before the skill reacts. Same principle as web qa-loop: mislabeling a real bug as a locator failure hides the bug behind a fake fix; mislabeling a broken selector as a bug leaves it broken forever. The signal patterns and the heal *mechanism* differ from web.

## LOCATOR_FAILURE (element couldn't be found/interacted with)

Signals (from `scripts/parse-report.js` patterns):
- `no such element`, `An element could not be located`, `Could not find element`, `NoSuchElementError`.
- WDIO waits: `still not displayed`, `still not existing`, `waitForDisplayed`, `waitForExist`, `element ... not found`.
- `is not clickable`, `not interactable` tied to a locator (not a subsequent value assertion).

→ Locator problem. Enter the heal loop for that locator ID (map the failing selector in the error back to its ID via `LOCATORS.md`).

## SESSION_FAILURE / environment down (not a locator)

Signals:
- `session ... (terminated|deleted|not created)`, `Could not start a new session`, `A new session could not be created`.
- `socket hang up`, `ECONNREFUSED`, Appium server unreachable.
- App crash / ANR: `Application ... crashed`, `instrumentation process ... died`.
- Device/emulator: `device ... not found`, `device offline`, `no devices/emulators found`.

→ The device/app/Appium is the problem, not any selector. **Never heal.** If these dominate a run, report "environment/session down — no locators healed, re-run once the device/app is back" and stop.

## MOBILE_FLAKE (element/interaction blip, retryable)

Signals: an OS permission dialog stole focus, keyboard overlay covered the target, cold-start timing, a one-off `StaleElementReference`. These *look* like LOCATOR_FAILURE but pass on a clean retry.

→ Handled by the **flake guard** below, not the heal loop.

## LOGIC_FAILURE (element found; expectation wrong or a real bug)

Signals: `expect(...)` assertion failed with the element located fine; wrong screen after navigation; a webview context-switch failure (see `webview-context.md`).

→ Never touch `LOCATORS.md`. Report as a real finding for a human (product bug, or a stale expectation in `TEST_CASES.md`).

## Environment/session health check (before healing anything)

If most/all specs failed and the errors carry SESSION_FAILURE signals, the environment is down — don't per-locator-heal against a dead session. Report and stop. Only proceed to the heal loop if the session was healthy and failures are genuinely per-element.

## Flake guard (before the first heal attempt per locator)

Re-run just that one failing test once, **unchanged**:
- Passes → flake (permission dialog, timing). Leave `Selector`/`Status`/`Fails` untouched, spend no heal attempt, note it "flaky, not healed" in the report.
- Fails again with the same LOCATOR_FAILURE shape → confirmed broken, proceed.

## The bounded heal loop (snapshot-based)

Config: `maxHealAttempts` (default 3, per locator/run) and `maxHealsPerRun` (default 20, run-wide circuit breaker).

**Ordering:** any `Status=QUEUED` locator (hit the cap last run) that is failing again goes to the **front** of the queue, ahead of newly-failing locators.

```
queued  = [ids in LOCATORS.md with Status == QUEUED]
failing = [ids with a confirmed LOCATOR_FAILURE this run, flake-guarded]
ordered = (queued ∩ failing) ++ (failing - queued)

healsThisRun = 0
for id in ordered:
  if healsThisRun >= maxHealsPerRun:
    if status != BROKEN: set Status=QUEUED, Note "heal cap reached <today> — queued for next run"
    log "queued (cap hit)"; continue        # never break — no silent drops

  # THE MOBILE DIFFERENCE: heal reads the captured failure-screen dump, it does not navigate live.
  dumpDir = qa-loop-out/.heal/<test-slug-for-this-locator's-test>
  source  = read dumpDir/source.xml ; context = read dumpDir/context.txt
  if source missing:
    set Status=BROKEN, Note "no failure dump captured — re-run to capture, then heal"; continue

  attempts = 0
  while attempts < maxHealAttempts:
    attempts += 1
    candidate = find <Element> in `source` and build a selector per locator-strategy.md
                # webview context => use web-style CSS ranking; native => native ranking
    if candidate is null (element absent from source):
      set Status=BROKEN, Note "not present in captured failure-screen source — needs human"; break
    if candidate != current platform selector:
      write LOCATORS.md: <platform> Selector=candidate, Status=HEALED, Fails+=1, append Change History
      healsThisRun += 1
      run sync-selectors.js                  # regenerate BEFORE retry
      retry just this one test
      if retry passes: set Status=VERIFIED, Fails=0, Last Verified=today; break
      if healsThisRun >= maxHealsPerRun: set Status=QUEUED, Note "cap reached mid-attempt"; break
      # else the fresh retry will produce a NEW dump; loop reads it next attempt
    else:
      # dump gives the same selector that's already failing -> nothing better to try
      set Status=BROKEN, Note "dump yields same failing selector — likely a real bug, not a locator drift"; break
  if loop exhausted without a pass and not already QUEUED/BROKEN:
    set Status=BROKEN, Note "needs human — exhausted <maxHealAttempts> heal attempts"
```

## Hard rules

- Never exceed `maxHealAttempts` (per locator) or `maxHealsPerRun` (per run) — always terminates, even under a systemic outage.
- Heal the **platform-specific** cell only. Never copy Android's selector into iOS's cell or vice-versa.
- Never heal from a dump that lacks the target element — `BROKEN` with that exact reason beats a guess.
- `QUEUED` ≠ `BROKEN`. Cap-hit-before-attempt is `QUEUED` (retried first next run); tried-and-failed is `BROKEN`.
- Every attempt (success or not) is logged. If the cap is hit, say so and list every queued locator distinctly.
- SESSION_FAILURE, MOBILE_FLAKE (that passed the guard), and LOGIC_FAILURE never enter this loop.
