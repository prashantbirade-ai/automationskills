---
name: appium-qa-loop
description: "Test cases to mobile locators (from app source or a captured page-source dump) to WebdriverIO+Appium automation, then a bounded snapshot-based self-healing loop, all tracked in one LOCATORS.md. For native/React-Native Android (iOS stubbed). Invoke with /appium-qa-loop."
metadata:
  trigger: /appium-qa-loop
author: Prashant Birade
---

# /appium-qa-loop

The mobile sibling of `/qa-loop`. Turn a React-Native/native app into runnable **WebdriverIO + Appium** test automation, where every selector is tracked in one Markdown file (`LOCATORS.md`) that is the single source of truth — and when a selector breaks, the run **captures the live screen's element tree at the moment of failure**, re-derives the correct locator from it, patches only `LOCATORS.md`, logs why, and retries — without you touching test logic.

This is the same two-artifact + POM + bounded-heal design as web `/qa-loop`. Read that skill's references if a concept here is unfamiliar; this file only documents what is **different for mobile**.

## Platform scope

- **Android** is fully wired now (Appium `UiAutomator2`).
- **iOS** is stubbed everywhere (a second selector column, a capabilities block) so it slots in later **with zero schema rework** — but iOS execution needs macOS + Xcode, so it stays inert until you have that path. Nothing here assumes iOS is runnable.
- App type assumed: **React Native / native**. Flutter is out of scope (its widget tree isn't a normal a11y tree — it needs `appium-flutter-driver` and a different locator model).

## Usage

```
/appium-qa-loop                                  # full pipeline on current dir - scan app source for screens/flows
/appium-qa-loop <path>                           # full pipeline - generate test cases from a file/folder (PRD, spec, test plan)
/appium-qa-loop "<free text requirement>"        # full pipeline from a pasted requirement
/appium-qa-loop generate <source>                # only (re)generate/extend TEST_CASES.md
/appium-qa-loop locators                         # only run locator discovery for IDs referenced but missing/unverified/broken
/appium-qa-loop build                            # only regenerate pages/*.page.ts + specs/*.spec.ts + selectors.generated.ts
/appium-qa-loop run [testId]                      # only run + self-heal (no regeneration)
/appium-qa-loop run --tag <@tag>                  # only run + self-heal specs whose test case has this tag (e.g. @smoke)
/appium-qa-loop status                            # summarize LOCATORS.md status counts + last run-history entry
/appium-qa-loop <arg> --max-heal-attempts <N>     # override maxHealAttempts for this run (default 3, persists)
/appium-qa-loop <arg> --app <path-to.apk>         # set/override the app under test (persists into appium.appPath)
```

## What appium-qa-loop is for

Same two rots as web qa-loop (selectors mixed into test logic; nobody wants to hand-fix broken selectors forever), fixed the same way:

- **`TEST_CASES.md`** — what to test, plain English, elements referenced by stable ID (`{{loc:pdp-add-to-cart}}`), never a raw selector.
- **`LOCATORS.md`** — the only place raw Appium selectors live. One row per element, **one selector cell per platform** (Android + iOS), plus status and an append-only heal history.

A generated `selectors.generated.ts` is derived from `LOCATORS.md`. Automation is **Page Object Model**: one generated `pages/<slug>.page.ts` per Screen/Flow wrapping the generated `element(id)` helper; `.spec.ts` files call those classes, never raw selectors. So a heal only ever touches `LOCATORS.md` — Page Object bodies and spec logic never change.

## The one honest difference from web qa-loop: snapshot heal, not live-navigate heal

Web qa-loop heals by driving a live browser (Playwright MCP) to **any** page to re-find a selector. On mobile there is no such free navigation by default. Instead:

- The WDIO run has an `afterTest` hook that, on any failure, dumps the **current screen's** `driver.getPageSource()` (XML element tree) + a screenshot + the current context into `qa-loop-out/.heal/<test-slug>/`.
- The heal loop reads that captured XML and re-derives the locator **from the screen where the test failed**.

Consequence — and state this in the report when it bites: **if the target element is on the failure screen, heal works; if navigation broke earlier and the app is on the wrong screen, the element won't be in the captured source and the loop cannot heal blind.** In that case mark the locator `BROKEN` with a note ("element not present in captured failure-screen source — needs human or a fresh discovery pass"), never guess.

> Enhancement (optional, not required): if an Appium/mobile **MCP server** is connected this session (a tool that can launch the app and query its live UI tree), the heal loop may re-discover interactively like web qa-loop instead of reading the static dump. Default assumes **no** such MCP and relies only on the captured dump — the skill works with zero extra infra.

## What You Must Do When Invoked

**Resolve the skill directory first:**
```
SKILL_DIR="$HOME/.claude/skills/appium-qa-loop"
```
(If installed project-locally at `.claude/skills/appium-qa-loop/`, use that path throughout.)

Parse flags before anything else: `--max-heal-attempts <N>` and `--app <path>` apply to this run **and persist** into `qa-loop-out/qa-loop.config.json` (read-patch-write one field). Whatever remains after stripping flags is the "argument."

Do not skip steps. Bare `/appium-qa-loop` (or `/appium-qa-loop <arg>`) runs Steps 1–6 in order. Subcommands map to a single step (see bottom).

### Step 1 — Init `qa-loop-out/`

- If `qa-loop-out/` doesn't exist: create it, `qa-loop-out/specs/`, `qa-loop-out/pages/`, `qa-loop-out/.heal/`.
- Copy every `templates/*.tmpl` into `qa-loop-out/<name-without-.tmpl>` with a no-clobber copy (`cp -n`) so re-running never wipes existing data. Two names need adjusting after copy: `gitignore` → `.gitignore`, and `qa-loop-json-reporter.js` stays as-is (it's required at run time by `wdio.conf.ts`, so it must sit next to it in `qa-loop-out/`).
- Patch `qa-loop-out/qa-loop.config.json`: if `--app` was passed, write it to `appium.appPath`; if `--max-heal-attempts` was passed, write `maxHealAttempts`. Read → patch one field → write; never sed JSON.
- If `appium.appPath` is still `null` after this AND the argument isn't a pure test-case source, ask **once** for the path to the `.apk` (and the `appPackage`/`appActivity` if known). Keep it to one short question — no multi-question requirements Q&A.
- The copied `wdio.conf.ts` reads `qa-loop.config.json` at load time (app path, caps, device, matrix, heal report dir) — no separate setup. `.gitignore` already excludes `.heal/` and scratch reports.

### Step 2 — Test case generation → `TEST_CASES.md`

Determine the source from the argument:
- **No argument:** scan the app source for screens/flows. For React Native: Grep/Glob for `testID=` props, screen/navigator files (`*Screen.tsx`, React Navigation route configs), and infer test cases per screen — at minimum the happy path plus obvious edge cases where a form/input exists (empty required field, invalid format).
- **A file/folder path:** read it (PRD, spec, test plan) and derive test cases.
- **Free text:** treat it directly as the requirement.

Append each case to `qa-loop-out/TEST_CASES.md` per `templates/TEST_CASES.md.tmpl`: a `TC-NNN` id, screen/flow, source, optional `Tags` (`@smoke` on the happy path + release-blockers; edge cases `@regression`-only or untagged), preconditions, numbered steps, expected result. Every step touching an element references it as `{{loc:some-kebab-case-id}}` — invent a stable id per distinct element, reuse across cases when it's the same element on the same screen. **Never invent a raw selector here** — that is Step 3's job.

For gestures (swipe/scroll to reveal an element, pull-to-refresh, long-press) write the intent in plain English in the step ("scroll down until {{loc:pdp-add-to-cart}} is visible") — Step 4 turns it into the right helper (see `references/gestures.md`).

Append new cases; never blindly rewrite the file — preserve existing content (including hand-edits), add only what's new.

### Step 3 — Locator discovery → `LOCATORS.md`

For every `{{loc:some-id}}` in `TEST_CASES.md` missing from `LOCATORS.md`, or present with Status `UNVERIFIED`/`BROKEN`:

Follow `references/locator-strategy.md` exactly — **app-source search first** (Grep for RN `testID` / native `accessibilityIdentifier` / Android `resource-id`), ranked `accessibility-id` > `resource-id`/`id` > `predicate`/`uiautomator-text` > `xpath`. If source search gives no confident match and a captured page-source dump exists for a relevant screen (from a prior failing run under `.heal/`), read that XML to resolve the element.

Write/update the row per `references/locators-schema.md`. Fill the **Android Selector** cell now; leave **iOS Selector** as `—` unless an iOS source/dump is available. Each selector string must work as the sole argument to WDIO's `$(...)` — e.g. `~add-to-cart`, `android=new UiSelector().resourceId("com.foxtale:id/addToCart")`, `-ios predicate string:label == "Add to Cart"`, or `//android.widget.Button[@text="Add to Cart"]`. Status is `VERIFIED` only if genuinely confident (a testID matched in source, or the element is present in a captured dump); otherwise `UNVERIFIED` with a Note — never guess to fill a cell.

### Step 4 — Build automation → Page Objects + specs + selectors.generated.ts

Generate WDIO POM. Spec files never call `$(...)` or a raw selector — only Page Object methods. Follow `references/page-object-model.md`.

1. Run: `node "$SKILL_DIR/scripts/sync-selectors.js" qa-loop-out/LOCATORS.md qa-loop-out/selectors.generated.ts`
2. Group `LOCATORS.md` rows by `Screen/Flow`. For each, generate `qa-loop-out/pages/<slug>.page.ts`: a class with a raw getter (`get <camelCaseId>()` returning `element('<id>')`) for every locator on that screen, plus a semantic action method per element role (input→`async set<Name>(v)`, button/link→`async tap<Name>()`, toggle→`async toggle<Name>()`). Gesture steps use the helpers from `references/gestures.md`. Webview steps wrap in a context switch per `references/webview-context.md`. **Only the Page Object imports `element` from `../selectors.generated`.**
3. For each test case, generate `qa-loop-out/specs/<tc-id-slug>.spec.ts`: a real Mocha/WDIO test instantiating the Page Object(s), carrying `Tags` into a title suffix used by `--mochaOpts.grep` (`/appium-qa-loop run --tag @smoke`). If a step creates a must-be-unique value, import `uniqueId` from `../test-data` and interpolate it — never into a value matching a fixed pre-seeded record (login creds stay literal).
4. If WDIO/Appium isn't installed (`@wdio/cli` missing from `package.json`), still write everything, but note it in the report and tell the user to `npm i -D @wdio/cli @wdio/local-runner @wdio/mocha-framework @wdio/appium-service @wdio/reporter appium && npx appium driver install uiautomator2` before the next run.

### Step 5 — Run + self-heal

1. Run: `npx wdio run qa-loop-out/wdio.conf.ts` (scope to one spec/tag per the subcommand table). The config auto-starts Appium (`@wdio/appium-service`), runs the `qa-loop-json-reporter`, and the `afterTest` hook dumps failure-screen source/screenshot/context into `qa-loop-out/.heal/<test-slug>/`.
2. Run: `node "$SKILL_DIR/scripts/parse-report.js" qa-loop-out` to get pre-classified failures (globs `.qa-report-*.json`).
3. Follow `references/failure-classification.md` exactly, in order:
   - **Environment/session health check** — if failures are widespread with session/launch signals (app didn't launch, device offline, `session ... terminated`), the environment is down: skip healing for the whole run, report it, stop. Don't burn heal attempts against a device that never started the app.
   - **Flake guard** — per locator, re-run that one failing test once unchanged before deciding it's broken (mobile flakes: permission dialogs, keyboard overlays, cold-start timing). A pass = "flaky," not "heal."
   - `LOCATOR_FAILURE` (confirmed) → heal it: read `qa-loop-out/.heal/<test-slug>/source.xml`, find the described element in that tree, re-derive per `references/locator-strategy.md`, update the **platform-specific** selector cell in `LOCATORS.md` (+ Fails, + Change History), resync (`sync-selectors.js`), retry that one test. Up to `maxHealAttempts` per locator, `maxHealsPerRun` total. **If the element is not in the captured source, mark `BROKEN` with that reason — never guess.**
   - `LOGIC_FAILURE` → report only, never touch `LOCATORS.md`.
4. Delete scratch `qa-loop-out/.qa-report-*.json` when done. Keep durable artifacts and the latest `.heal/` dumps (they're the heal evidence).

### Step 6 — Report

Append to `qa-loop-out/run-history.md` per `templates/run-history.md.tmpl` and print a concise summary: pass/fail counts; whether the health check failed (healing skipped); every locator flagged flaky-not-healed; every locator healed (`id`: old → new, per platform); every locator `QUEUED` (heal cap hit — listed distinctly from BROKEN); every locator `BROKEN` (needs human — always listed, plus whether it was "not in captured source"); every `LOGIC_FAILURE` as a real finding; whether the `maxHealsPerRun` cap was hit.

Additionally, list every element that had to fall back to `xpath`/`uiautomator-text` (Notes flagged `FRAGILE`) as **"testID candidates"** — screens the RN team could make testable by adding a `testID`. This is high-leverage; surface it every run.

---

## For `/appium-qa-loop generate <source>`
Run Step 1 (init only), then Step 2 only.

## For `/appium-qa-loop locators`
Run Step 3 only, against IDs currently referenced in `TEST_CASES.md`.

## For `/appium-qa-loop build`
Run Step 4 only.

## For `/appium-qa-loop run [testId]`
Run Step 5 only. If `testId` given, scope the `wdio` run and report parsing to that one spec. If `--tag <@tag>` given, add `--mochaOpts.grep <@tag>` so only tagged specs run.

## For `/appium-qa-loop status`
Read `qa-loop-out/LOCATORS.md`, count rows by `Status`, read the last `run-history.md` entry, print both — no writes.

---

## Honesty rules

- Never write a selector to `LOCATORS.md` without reasonable confidence — `UNVERIFIED` + an honest Note beats a wrong guess that corrupts the source of truth.
- Never heal from a captured source that doesn't actually contain the target element — mark `BROKEN` with that exact reason instead.
- Never bury a `BROKEN` locator or a `LOGIC_FAILURE` — always surface both explicitly.
- Never exceed `maxHealAttempts` (per locator) or `maxHealsPerRun` (per run) — always terminate and say so when a cap is hit.
- Never write `BROKEN` for a locator that hit the cap before any attempt — write `QUEUED`.
- A heal only ever changes `LOCATORS.md` + the regenerated `selectors.generated.ts` — never `TEST_CASES.md`, never a Page Object body, never a spec's step logic.
- Specs call Page Object methods, never `$(...)` or a raw selector directly.
- Heal the platform-specific cell only — fixing Android tells you nothing about the iOS selector; never copy one platform's selector into the other's cell.
- Never hardcode credentials or device secrets under `qa-loop-out/` — they come from `process.env` at run time only.
- Never enter the heal loop for a `LOGIC_FAILURE` or a session/environment outage.

## Reference files

- `references/locators-schema.md` — the per-platform `LOCATORS.md` table + status lifecycle.
- `references/locator-strategy.md` — Appium/RN locator ranking + source-first, dump-fallback discovery.
- `references/page-object-model.md` — WDIO POM conventions.
- `references/failure-classification.md` — classifying Appium failures + the snapshot heal loop.
- `references/gestures.md` — swipe/scroll/long-press helpers (no web equivalent).
- `references/webview-context.md` — native ↔ webview switching (Foxtale checkout).
