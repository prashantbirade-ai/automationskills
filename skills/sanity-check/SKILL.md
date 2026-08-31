---
name: sanity-check
description: >
  QA Automation Agent that compares a live website against a preview/optimized theme URL to detect
  regressions after speed optimization or theme changes. Use this skill whenever the user provides
  two URLs (live vs preview/staging) and wants to verify no functionality is broken, compare behavior
  between environments, run a sanity check, or validate that optimization did not break existing flows.
  Also trigger when users say things like "compare live vs preview", "sanity check after optimization",
  "check for regressions", "validate theme changes", "make sure nothing broke", or "QA both environments".
  Always use this skill when two website URLs are provided for functional comparison testing.
author: Prashant Birade
---

# Sanity Check QA Skill

## Overview

This skill runs a full functional comparison between a **live website** and a **preview/optimized theme URL**
to detect regressions after speed optimizations or theme changes.

**Inputs:**
- Live website URL (baseline/reference)
- Preview theme URL (optimized version to validate)
- Slack channel name or ID (optional — for bug alerts)

**Output:**
- Structured regression report in Excel (`.xlsx`)
- Console summary of mismatches by page and feature
- Slack alert with bug summary (if Slack is connected)

---

## Step 0 — Setup

Install dependencies:

```bash
pip install playwright openpyxl requests --break-system-packages -q
python -m playwright install chromium
```

Verify both URLs are accessible:

```bash
curl -s -o /dev/null -w "%{http_code}" <LIVE_URL>
curl -s -o /dev/null -w "%{http_code}" <PREVIEW_URL>
```

If either returns `000` or `403`, inform the user and ask them to check network access or provide
alternative credentials/tokens for preview URLs.

---

## Step 1 — Navigate Both Sites

Use Playwright to crawl and capture state from both environments. Follow the page hierarchy:

1. **Homepage** — layout, hero, banners, nav links, CTA buttons
2. **Collection pages** — product listing grid, filters, sort, pagination
3. **Product pages** — product details, images, variants, pricing, ATC button
4. **Cart** — items, quantities, subtotal, coupon input, GWP/freebies
5. **Checkout flow** — form fields, order summary, payment options (do NOT submit real orders)

For each page, capture:
- Full page screenshot
- DOM snapshot of key elements (see `references/selectors.md`)
- Console errors (JavaScript errors)
- Network failures (failed requests)
- Page load time (ms)

```bash
python scripts/crawl_site.py --url <URL> --env live|preview --out /tmp/<env>/
```

---

## Step 2 — Compare Functionality

Read `references/validation-rules.md` for full check definitions.

**Quick validation matrix:**

| Feature | What to Check |
|---|---|
| Product Listing | Count of products, images load, titles/prices visible |
| Product Details | Title, description, images, price match between envs |
| Variant Selection | All variants selectable; price updates on selection |
| Price Updates | Correct price shown per variant; compare-at price visible if on sale |
| Add to Cart | ATC button clickable; cart count increments; item added correctly |
| Cart Behavior | Correct items, quantities, prices; subtotal calculates correctly |
| Coupon/Discount | Coupon field present; valid code applies correctly; error on invalid |
| Freebies/GWP | GWP triggers correctly at threshold; appears in cart |
| Navigation & Links | All nav links resolve; no 404s; breadcrumbs correct |
| Search | Search returns relevant results; no errors on empty query |
| Login/Logout | Login form works; session persists; logout clears session |

Run the comparison:

```bash
python scripts/compare_functional.py \
  --live /tmp/live/ \
  --preview /tmp/preview/ \
  --out /tmp/comparison_results.json
```

---

## Step 3 — Regression Detection

For every check, classify result as:

- ✅ **PASS** — Live and Preview behave identically
- ⚠️ **WARNING** — Minor difference, low user impact
- ❌ **FAIL** — Functional mismatch = regression bug

**Regression trigger conditions:**

| Category | Fail Condition |
|---|---|
| Broken UI | Element missing/invisible that exists on live |
| Missing Elements | Button, image, text, section absent in preview |
| Incorrect Data | Wrong price, title, description, variant count |
| Non-working Buttons | ATC, coupon apply, nav, search not clickable/responding |
| Incorrect Pricing | Price mismatch between live and preview for same variant |
| Variant Issues | Variant not selectable, wrong options, missing swatches |
| Cart Mismatch | Wrong item, qty, or price in cart vs live behavior |
| JavaScript Errors | Errors in console not present on live site |
| Load Failure | Page fails to render or layout breaks |

---

## Step 4 — Performance Sanity Check

For each page on both environments, record:

- **Time to First Byte (TTFB)**
- **DOM Content Loaded (ms)**
- **Page fully loaded (ms)**
- **Layout Shift** — visible reflow or broken layout after load

Flag if:
- Preview page load time is significantly **slower** than live (>20% regression)
- Layout shifts or broken layouts observed after JS execution
- Images fail to load or show broken icons

```bash
python scripts/perf_check.py --live-url <URL> --preview-url <URL> --out /tmp/perf_results.json
```

---

## Step 5 — Generate Report

```bash
python scripts/generate_report.py \
  --comparison /tmp/comparison_results.json \
  --perf /tmp/perf_results.json \
  --out /mnt/user-data/outputs/SanityCheck_Report.xlsx
```

**Report structure:**

Each row = one issue found. Columns:

| Column | Description |
|---|---|
| Issue ID | REG-001, REG-002... |
| Page | Homepage / Collection / Product / Cart / Checkout |
| Feature | e.g. "Add to Cart", "Variant Selection" |
| Issue | Short description of the mismatch |
| Live Behavior | What happens on the live site |
| Preview Behavior | What happens on the preview/optimized site |
| Impact | Critical / Major / Minor |
| Status | Open |
| Notes | Additional context, error messages, screenshots |

**Severity guide:**
- **Critical** — Core flow broken (ATC, checkout, payment)
- **Major** — Feature broken but workaround exists (search, login, coupon)
- **Minor** — Visual difference or minor data mismatch with no user impact

**Deduplication:** Merge identical issues on the same page+feature into one row.

---

## Step 6 — Slack Alert

After generating the report, **always** send a Slack alert using `Slack:slack_send_message`.

**Hardcoded channel:** `C0AM1HJJ610` (`#sanity-check-alert`)
No need to ask the user for a channel — always send to this channel ID.

**Always send after every run**, regardless of whether bugs were found.

**Message format:**

```
🔍 *Sanity Check Report — [DATE]*

*Live:* <LIVE_URL>
*Preview:* <PREVIEW_URL>

*Verdict:* ❌ Regressions Found — Do NOT Deploy  OR  ✅ Safe to Deploy

📊 *Summary:*
• 🔴 Critical: X
• 🟠 Major: X
• 🟡 Minor: X
• Total Issues: X

🔴 *Critical Issues:*
• [REG-001] Page > Feature: Issue description
• [REG-002] Page > Feature: Issue description

🟠 *Major Issues (top 3):*
• [REG-003] Page > Feature: Issue description
(+N more in full report)

📎 Full Excel report generated. Review all issues before deploying.
```

**Message rules:**
- 0 issues found → send a clean ✅ pass message with "Safe to Deploy"
- Critical issues → list ALL of them individually, no limit
- Major issues → list top 3 only, add `(+N more in full report)` if more exist
- Minor issues → show count only, no individual listing
- Keep under 3000 chars to avoid Slack truncation

**Tool call:**
```
Slack:slack_send_message(
  channel_id = "C0AM1HJJ610",
  message = "<formatted message>"
)
```

After sending, confirm to the user: "✅ Slack alert sent to #sanity-check-alert"

---

## Step 7 — Present Results

```python
present_files(["/mnt/user-data/outputs/SanityCheck_Report.xlsx"])
```

Always summarize:
- Total issues found
- Count by severity (Critical / Major / Minor)
- Pages with most regressions
- Top 3 highest-impact bugs
- Overall verdict: **✅ Safe to deploy** or **❌ Regressions found — do not deploy**
- Confirm whether Slack alert was sent

---

## Output Format (Console / Inline)

When reporting issues inline, always use this format:

```
Page: [Page name]
Feature: [Feature name]
Issue: [Short description]
Live Behavior: [What live does]
Preview Behavior: [What preview does]
Impact: [Critical / Major / Minor]
```

---

## Handling Network Restrictions

If the sandbox cannot reach the URLs:

1. Detect via curl exit code `000`
2. Inform the user clearly: "I cannot reach `<URL>` from this environment."
3. Provide `scripts/crawl_site.py` for the user to run locally
4. Ask them to upload HAR files, screenshots, or DOM snapshots
5. Proceed with comparison using uploaded artifacts

---

## Rules

- **Never ignore functional differences** — if behavior differs, it is a regression candidate
- **Focus on real user flows** — test what a shopper would actually do
- **Avoid duplicate issues** — deduplicate by page + feature + behavior
- **No real purchases** — stop before submitting real orders at checkout
- **Zero tolerance on Critical flows** — any ATC, cart, or checkout regression = block deployment

---

## Reference Files

- `references/validation-rules.md` — Full validation rules per feature
- `references/selectors.md` — CSS selectors for common ecommerce elements

## Scripts

- `scripts/crawl_site.py` — Playwright crawler for both environments
- `scripts/compare_functional.py` — Functional diff engine
- `scripts/perf_check.py` — Performance metrics collector
- `scripts/generate_report.py` — Excel regression report builder

---

## Slack MCP Integration

This skill uses the **Slack MCP** (already connected) to send alerts. No webhook URL or token needed.

**Hardcoded alert channel:** `C0AM1HJJ610` → `#sanity-check-alert`
Always use this channel ID. Never ask the user for a channel.

**Available Slack tools:**
- `Slack:slack_send_message` — send the alert message

**If Slack MCP is NOT connected:**
- Inform the user: "Slack is not connected. Connect Slack in your Claude settings to enable alerts."
- Still complete the full QA and Excel report
- Show the formatted alert message in the conversation so user can post it manually
