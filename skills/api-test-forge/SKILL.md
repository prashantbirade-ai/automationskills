---
name: api-test-forge
description: >
  Generates comprehensive, prioritized API test cases (P0–P3) from any input: Postman collection
  JSON, OpenAPI/Swagger YAML or JSON spec, or a plain endpoint description. Covers all test
  dimensions: Positive, Negative, Edge, Security, and Performance boundary cases.
  Always use this skill when the user pastes or uploads a Postman collection, Swagger/OpenAPI
  spec, or describes an API endpoint and asks for test cases, test coverage, API QA, or
  verification scenarios — even casually ("what should I test for this API", "give me test cases
  for this endpoint"). Output is always THREE formats: Markdown table + Google Apps Script (.gs)
  + Playwright API spec file (.spec.ts). Also surfaces code-level bugs during parsing (Notable
  Bugs section with repro steps and fixes) and runs an OWASP API Security Top 10 (2023) pass —
  BOLA, BFLA, JWT, SSRF, injection — so use it for API security tests, pentest
  checklists, or OWASP coverage. Works for any domain:
  e-commerce, POS, fintech, SaaS, internal microservices, integrations.
author: Prashant Birade
---

# API Test Forge

Generates P0–P3 prioritized API test cases from Postman collections, OpenAPI/Swagger specs,
or plain endpoint descriptions. Always produces three outputs:

1. **Markdown table** — for documentation and review
2. **Google Apps Script (.gs)** — to populate a Google Sheet
3. **Playwright API spec (.spec.ts)** — ready-to-run automation
4. **Notable Bugs section** — every code-level bug found during parsing, with full steps to reproduce

---

## Step 1 — Parse the Input

### If Postman Collection (JSON)
Extract from each request item:
- `name`, `request.method`, `request.url.raw`, `request.url.path`
- `request.header` → auth headers, content-type
- `request.body.raw` → JSON body schema (fields, types, required/optional)
- `response[]` → example response shapes and status codes

### If OpenAPI / Swagger (YAML or JSON)
Extract for each `paths` entry:
- HTTP method + path
- `parameters` → path, query, header params (name, in, required, schema.type)
- `requestBody.content.application/json.schema` → body fields
- `responses` → status codes and response schemas
- `security` → auth scheme (Bearer, API Key, OAuth2, etc.)
- `tags` → use as module grouping

### If Plain Description
Ask the user to confirm:
- Method + path
- Required vs optional body/query params
- Auth type (Bearer, API Key, Basic, None)
- Expected success response (status + key fields)
- Known error responses

---

## Step 2 — Infer Domain Context

After parsing, classify the API domain to apply domain-specific edge cases:

| Domain Signal | Examples | Extra Edge Cases Applied |
|---|---|---|
| Auth / Identity | `/login`, `/token`, `/refresh`, `/otp` | Expired token, token reuse, brute force |
| Payments / Orders | `/orders`, `/payments`, `/refund`, `/checkout` | Duplicate order, negative amount, currency mismatch |
| Cart / Carting | `/cart`, `/cart/items`, `/add-to-cart`, `/line-items`, `/cart/update`, `/cart/remove` | Negative/zero qty, qty above max limit, out-of-stock add, invalid/non-existent SKU, client-supplied total/price tampering, freebie / excluded / mystery-box item wrongly counted in offer or tier |
| Inventory / POS | `/inventory`, `/stock`, `/transfer`, `/pos` | Zero stock, oversell, concurrent writes |
| User / Profile | `/users`, `/profile`, `/address` | Duplicate email, PII injection, missing required fields |
| File / Media | `/upload`, `/image`, `/document` | File size limit, wrong MIME type, empty file |
| Search / Filter | `/search`, `/filter`, `/list` | Empty result, special chars, very large result set |
| Generic / Unknown | All others | Standard set only |

---

## Step 3 — Generate Test Cases

### Priority Tiers

| Priority | Count | What it covers |
|---|---|---|
| **P0** | 3–5 | System-critical: service returns 200 with valid payload, auth-required endpoint rejects unauthenticated, **access-control bypass (BOLA/BFLA), JWT signature/claim bypass** |
| **P1** | 6–8 | Core business logic: required field missing, wrong type, boundary values, **excessive data exposure, missing rate limit, SSRF, NoSQL/command injection on auth/search** |
| **P2** | 6–8 | Extended validation: optional fields, partial payloads, enum violations, **CORS/security misconfig, shadow APIs, XXE, SSTI, TLS** |
| **P3** | 4–6 | Edge + Security: injection, oversized payloads, concurrent requests, rate limit, **schema-driven fuzzing** |

**Total: 20–30 cases per endpoint group**

---

### Universal Test Case Checklist

Apply ALL of the following categories — skip only if genuinely not applicable (note why):

#### ✅ Positive (P0–P1)
- [ ] Happy path — all required fields, valid values → 200/201
- [ ] Minimal payload — only required fields, no optional → success
- [ ] Full payload — all fields including optional → success
- [ ] Boundary-valid — values exactly at min/max allowed (e.g., string length, numeric range)

#### ❌ Negative (P1–P2)
- [ ] Missing required field → 400 + descriptive error
- [ ] Wrong data type (string where int expected) → 400
- [ ] Invalid enum value → 400
- [ ] Empty string on required field → 400
- [ ] Null value on required field → 400
- [ ] Extra/unknown fields → 200 (ignored) or 400 (strict schema)

#### 🛒 Cart / Carting Negative (P1–P2) — apply when cart / line-item endpoints are present
Parallel to the pricing-negative coverage (Payments/Orders row). Apply these whenever the input
exposes add-to-cart, update-cart, remove-from-cart, or line-item endpoints.
- [ ] Negative quantity (`qty: -1`) → 400; must never decrement stock or reduce cart total
- [ ] Zero quantity on add (`qty: 0`) → 400 or no-op; must not create a phantom line item
- [ ] Quantity above max limit (e.g. `qty: 251` when max is 250) → clamped to max or 400; never unbounded
- [ ] Add out-of-stock / `sold_out` SKU → rejected; if allowed in, auto-removed at checkout (`removeOutOfStockItems`)
- [ ] Add non-existent / invalid SKU → 404/400; no line item created
- [ ] Client-supplied `cartTotal` / `price` in payload → ignored; server recalculates from SKU × qty (no price tampering)
- [ ] Duplicate add of same SKU → merged into one line (qty incremented); not duplicated as separate lines
- [ ] Freebie / `isFreeProduct` line (Shopify line total = ₹0) → excluded from tier qty + price progression
- [ ] `excludeFromBxayOffers` product → present in cart but NOT counted in offer/BXAY calculation
- [ ] Mystery-box / `is_mystery_product` item → excluded from quantity/price progression
- [ ] `showSavings` / savings banner shown only when a real offer is applied — not when listing > subtotal alone
- [ ] Update / remove line for an item not in cart → 400/404; no silent create or 500

#### 🔐 Auth / Authorization (P0–P1)
- [ ] No auth token → 401
- [ ] Expired/invalid token → 401
- [ ] Valid token, wrong role/scope → 403
- [ ] Correct auth → proceeds normally (P0)

#### 🔢 Boundary / Edge (P2–P3)
- [ ] Value at exact min boundary
- [ ] Value at exact max boundary
- [ ] Value one below min → 400
- [ ] Value one above max → 400
- [ ] Empty array where array expected → handle gracefully
- [ ] Very large string / payload (>1MB body or 10k char string)
- [ ] Special characters in string fields (`<script>`, `' OR 1=1`, `\n`, `{}`)
- [ ] Unicode / emoji in string fields

#### ⚡ Performance / Reliability (P3)
- [ ] Rapid sequential requests (same payload × 5) → no duplicate creation
- [ ] Concurrent requests (parallel same payload) → idempotency / no race condition
- [ ] Rate limit threshold → 429 (if documented)

#### 🛡️ Security — OWASP API Top 10 (2023) mapped
Full payloads, assertions, and per-method triggers live in `references/owasp-api-security.md`.
Read it when generating these cases. Priorities below reflect severity, not the P3 default.

**Always test (every API group):**
- [ ] BOLA — access another user's object with a valid token (needs User A + User B) → 403/404 (P0, API1)
- [ ] BFLA — lower-privilege role hits an admin function / method swap → 403 (P0, API5)
- [ ] JWT attacks — `alg:none`, algorithm confusion, `kid` injection, claim tampering → 401 (P0, API2, when JWT auth)
- [ ] Excessive data exposure — raw response leaks `password_hash`/tokens/admin flags/internal notes (P1, API3)
- [ ] Rate limiting — 50 rapid login hits → 429; `page_size=999999&limit=-1` capped, not 500 (P1, API4)
- [ ] Security misconfig — arbitrary `Origin` reflected with `credentials=true`; stack traces in error body (P2, API8)
- [ ] Shadow/zombie APIs — deprecated versions, `/internal/debug/*`, `/swagger.json`, introspection still live (P2, API9)
- [ ] SQL injection in string params → 400/422, never 500 (P3, `security-test-payloads.md`)
- [ ] XSS payload in string params → not echoed unescaped (P3)
- [ ] Mass assignment — protected fields (`role`, `isAdmin`) in body → ignored (P1, API3)
- [ ] Schema-driven fuzzing — mutate each field per type → no 500s/crashes (P3)

**Conditional (only when the feature is present):**
- [ ] Sensitive-flow abuse — script 200× checkout/promo redemption → anti-automation triggers (P1, API6)
- [ ] SSRF — URL param → `169.254.169.254`, `127.0.0.1`, `file://` → rejected, no metadata leak (P1, API7, URL-accepting param)
- [ ] NoSQL injection — `{"$ne":""}` on login, `$where` in search → 400/422 (P1, Mongo-style backend)
- [ ] Command injection — `report; id`, `report$(sleep 5)` in a param reaching a shell → 400, no delay (P1)
- [ ] XXE — swap Content-Type to XML with an external entity → 415/400, no file read (P2)
- [ ] SSTI — `${7*7}` / `{{7*7}}` in a rendered field → literal string, never `49` (P2)
- [ ] GraphQL — introspection query + batched mutations → introspection off, batching rate-limited (P1, `/graphql`)
- [ ] CSRF — cookie session without/stale `X-CSRF-Token` → rejected; `SameSite` set (P1, cookie auth only)
- [ ] Unsafe upstream consumption — upstream 308 redirect / injected data → app validates, doesn't blindly follow (P2)
- [ ] TLS — plain HTTP + TLS 1.1 handshake → redirected/refused; HSTS present (P2)

---

## Step 4 — Test Case Schema

Every test case must have these fields:

| Field | Description |
|---|---|
| `TC_ID` | Format: `API_<METHOD>_XXX` e.g. `API_POST_001`, `API_GET_012` |
| `Endpoint` | `METHOD /path` e.g. `POST /api/v1/orders` |
| `Sub-Feature` | Specific scenario group e.g. "Auth Validation", "Body Schema" |
| `Test Case Title` | Action + expected outcome |
| `Request Setup` | Auth header, body payload, query params — specific values |
| `Expected Status` | HTTP status code e.g. `200`, `400`, `401` |
| `Expected Response` | Key fields/values in response body |
| `Type` | Positive / Negative / Boundary / Edge / Security |
| `Priority` | P0 / P1 / P2 / P3 |
| `Automation Status` | Automatable / Manual Only / Needs Mock |

---

## Step 5 — Outputs

### Output 1: Markdown Table

```markdown
## API: POST /api/v1/orders

| TC_ID | Sub-Feature | Test Case Title | Request Setup | Expected Status | Expected Response | Type | Priority |
|---|---|---|---|---|---|---|---|
| API_POST_001 | Happy Path | Valid order creation with all required fields | Auth: Bearer {token}, Body: {customerId, items[], total} | 201 | `{orderId, status: "created"}` | Positive | P0 |
| API_POST_002 | Auth | Request without Authorization header | No auth header, valid body | 401 | `{error: "Unauthorized"}` | Negative | P0 |
...
```

---

### Output 2: Google Apps Script

Follow these rules exactly — same pattern as existing skills:

```javascript
function populateAPITestSheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();

  // Sheet name derived from endpoint: e.g. "POST_orders_TC"
  const sheetName = 'POST_orders_TC';
  let sheet = ss.getSheetByName(sheetName);
  if (sheet) ss.deleteSheet(sheet);
  sheet = ss.insertSheet(sheetName);

  const headers = [
    'TC_ID', 'Endpoint', 'Sub-Feature', 'Test Case Title',
    'Request Setup', 'Expected Status', 'Expected Response',
    'Type', 'Priority', 'Automation Status'
  ];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
  sheet.setFrozenRows(1);

  const headerRange = sheet.getRange(1, 1, 1, headers.length);
  headerRange.setBackground('#1B4F72');
  headerRange.setFontColor('#FFFFFF');
  headerRange.setFontWeight('bold');

  // Priority color coding via conditional formatting
  // P0 = red bg (#FADBD8), P1 = orange (#FDEBD0), P2 = yellow (#FEF9E7), P3 = white
  const priorityCol = 9; // Column I
  const lastRow = data.length + 1;
  const rules = [];
  const p0Rule = SpreadsheetApp.newConditionalFormatRule()
    .whenTextEqualTo('P0').setBackground('#FADBD8')
    .setRanges([sheet.getRange(2, priorityCol, lastRow, 1)]).build();
  const p1Rule = SpreadsheetApp.newConditionalFormatRule()
    .whenTextEqualTo('P1').setBackground('#FDEBD0')
    .setRanges([sheet.getRange(2, priorityCol, lastRow, 1)]).build();
  const p2Rule = SpreadsheetApp.newConditionalFormatRule()
    .whenTextEqualTo('P2').setBackground('#FEF9E7')
    .setRanges([sheet.getRange(2, priorityCol, lastRow, 1)]).build();
  rules.push(p0Rule, p1Rule, p2Rule);
  sheet.setConditionalFormatRules(rules);

  const data = [
    // ['TC_ID', 'Endpoint', 'Sub-Feature', 'Title', 'Request Setup', 'Status', 'Response', 'Type', 'Priority', 'Automation'],
  ];

  if (data.length > 0) {
    sheet.getRange(2, 1, data.length, headers.length).setValues(data);
  }

  sheet.autoResizeColumns(1, headers.length);
  SpreadsheetApp.getUi().alert(`✅ ${data.length} API test cases added to ${sheetName} sheet.`);
}

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('QA Tools')
    .addItem('Populate API Test Cases', 'populateAPITestSheet')
    .addToUi();
}
```

**Critical Apps Script Rules (never violate):**
- Always `setValues()` with 2D array — never per-cell `setValue()`
- Always null-check + delete/recreate sheet
- Never call `setFrozenColumns(0)` — throws runtime error
- Use `\n` for multi-line content in a single cell
- Declare `data` array BEFORE using it in conditional format range
- Each endpoint group gets its own sheet tab and function
- One shared `onOpen()` registers all menu items

---

### Output 3: Playwright API Spec (.spec.ts)

Pattern: `tests/api/<resourceName>.api.spec.ts`

```typescript
import { test, expect, APIRequestContext } from '@playwright/test';

// Config: set baseURL in playwright.config.ts
// Auth: set API_TOKEN in .env or playwright.config.ts extraHTTPHeaders
// Test data: <list any required pre-existing records or mocks>

const BASE_PATH = '/api/v1/orders';

test.describe('API: POST /api/v1/orders', () => {

  // ── P0: Critical Path ─────────────────────────────────────────────────
  test('API_POST_001 | P0 | valid payload returns 201 with orderId', async ({ request }) => {
    const res = await request.post(BASE_PATH, {
      data: { customerId: 'CUST_001', items: [{ sku: 'SKU_A', qty: 1 }], total: 499 }
    });
    expect(res.status()).toBe(201);
    const body = await res.json();
    expect(body).toHaveProperty('orderId');
    expect(body.status).toBe('created');
  });

  test('API_POST_002 | P0 | missing auth token returns 401', async ({ request }) => {
    const res = await request.post(BASE_PATH, {
      headers: { Authorization: '' },
      data: { customerId: 'CUST_001', items: [], total: 0 }
    });
    expect(res.status()).toBe(401);
  });

  // ── P1: Field Validation ───────────────────────────────────────────────
  test('API_POST_003 | P1 | missing required field "customerId" returns 400', async ({ request }) => {
    const res = await request.post(BASE_PATH, {
      data: { items: [{ sku: 'SKU_A', qty: 1 }], total: 499 }
    });
    expect(res.status()).toBe(400);
    const body = await res.json();
    expect(body.error).toContain('customerId');
  });

  // ── P2: Edge Cases ─────────────────────────────────────────────────────
  test('API_POST_010 | P2 | empty items array is handled gracefully', async ({ request }) => {
    const res = await request.post(BASE_PATH, {
      data: { customerId: 'CUST_001', items: [], total: 0 }
    });
    expect([400, 422]).toContain(res.status());
  });

  // ── P3: Security ───────────────────────────────────────────────────────
  test('API_POST_025 | P3 | SQL injection in string field returns 400 or sanitized', async ({ request }) => {
    const res = await request.post(BASE_PATH, {
      data: { customerId: "' OR 1=1 --", items: [], total: 0 }
    });
    expect([400, 422]).toContain(res.status());
    // Must NOT return 500 (server error = injection reached DB layer)
    expect(res.status()).not.toBe(500);
  });

});
```

**Playwright API Spec Rules:**
- File: `tests/api/<resource>.api.spec.ts`
- No POM needed for pure API tests — use `request` fixture directly
- Test title format: `TC_ID | Priority | description`
- Group tests under `test.describe` per endpoint
- P0 block first, then P1, P2, P3 — use inline comments as separators
- Security tests must assert `status !== 500` (server error = vulnerability signal)
- Use `expect([400, 422]).toContain(res.status())` for flexible error code assertions
- Add `test.skip` with `// TODO: needs mock` for cases requiring external service mocks

---

## Step 6 — Multi-Endpoint Collections

When a Postman collection or Swagger spec has multiple endpoints, generate:

```
## Summary

| # | Endpoint | TC Count | P0 | P1 | P2 | P3 | Sheet Tab | Spec File |
|---|---|---|---|---|---|---|---|---|
| 1 | POST /orders | 24 | 4 | 7 | 8 | 5 | POST_orders_TC | orders.api.spec.ts |
| 2 | GET /orders/:id | 18 | 3 | 6 | 6 | 3 | GET_order_TC | orders.api.spec.ts |
| 3 | PUT /orders/:id | 22 | 4 | 7 | 7 | 4 | PUT_order_TC | orders.api.spec.ts |
```

- Group related methods (GET/POST/PUT/DELETE same resource) into one `.spec.ts` file
- Each endpoint gets its own `test.describe` block within that file
- Each endpoint gets its own Google Sheet tab and Apps Script function
- One shared `onOpen()` registers all tabs

---

## Step 7 — Notable Bugs Section (ALWAYS generate this)

After generating test cases, scan every endpoint in the input for code-level bugs, design flaws,
and security issues found in the spec notes, response descriptions, and documented behaviours.
**Always output a Notable Bugs section** at the end of the Markdown report, even if only 1–2 bugs
are found. If no bugs are found, write "No notable bugs identified."

---

### 7A — False Positive Gate (run BEFORE reporting any bug)

A false positive bug is one that appears to be a defect but is actually correct behaviour,
a misread spec, an environment limitation, or an infrastructure artefact. Industry research
shows over 76% of static analysis bug alarms in production codebases are false positives.
Every reported bug must pass ALL five gates below before being written into the output.
**If a bug fails any gate, do NOT report it — discard it silently.**

#### Gate 1 — Source Evidence Gate
**Question:** Is the bug backed by explicit evidence from the spec/notes/API reference?

The bug must be traceable to at least ONE of:
- An explicit note in the API reference (e.g. "uses MedusaRequest not AuthenticatedMedusaRequest")
- A documented response behaviour that contradicts REST standards (e.g. "errors return HTTP 200")
- An explicit warning in the spec (e.g. "known bug", "SQL injection risk", "TODO", "deferred fix", "likely unintentional")
- A response schema where the actual status codes documented contradict the method semantics

**FAIL this gate if:** The bug is only an assumption ("this probably doesn't validate"), a guess
("the endpoint might be unauthenticated"), or based on something NOT stated in the source material.
Do not infer bugs from silence — absence of documentation is not evidence of a defect.

#### Gate 2 — Reproduction Plausibility Gate
**Question:** Can this bug be reproduced with a specific, deterministic HTTP request?

The bug must be reproducible by:
- Sending a specific HTTP method + path + headers + body combination, OR
- Sending two requests in a defined sequence or in parallel, OR
- Querying a database/state after a specific request

**FAIL this gate if:** Reproduction requires guessing internal state, requires production data
that cannot be described generically, or depends on timing/environment that cannot be controlled.
Mark such bugs as "Needs Investigation" with the specific unknown called out — do not fabricate
reproduction steps.

#### Gate 3 — Infrastructure vs Code Gate
**Question:** Is the bug in application code, or is it an infrastructure/environment artefact?

Separate these clearly:
- **Code bug** — wrong request type, missing validation, hardcoded value, bad SQL — these exist
  regardless of deployment environment and will be exploitable when routing is fixed
- **Infrastructure artefact** — CDN returning 405, env variable missing, wrong DNS — these do
  not represent application code defects

**FAIL this gate if:** The only evidence is an infrastructure response (e.g. AWS S3 405, Nginx
502, DNS timeout). **PASS with a caveat note if:** The infrastructure is masking a confirmed
code-level bug — report the code bug AND document the infrastructure observation separately
as an "Investigation Note" block within the bug entry, exactly as shown in the example below.

#### Gate 4 — Duplicate Gate
**Question:** Has this bug already been reported in this output under a different angle?

Check every previously written bug entry before adding a new one. Two bugs are duplicates if:
- They share the same root cause (same missing check, same wrong type, same hardcoded value)
- They affect the same field/condition, just described differently

**FAIL this gate if:** The new bug is the same root cause as an existing entry. Merge findings
into the existing entry as an "Also affects:" note instead.

#### Gate 5 — Severity Justification Gate
**Question:** Is the priority level assigned proportional to the actual confirmed impact?

| Assigned Priority | Required evidence to justify it |
|---|---|
| **P0** | Confirmed auth bypass OR confirmed SQLi vector OR confirmed data corruption path — all from source, not assumption |
| **P1** | Confirmed data loss path OR confirmed broken core workflow — backed by spec/notes |
| **P2** | Confirmed wrong behaviour (wrong status, wrong filter, missing field) — backed by spec |
| **P3** | Confirmed minor inconsistency — backed by spec note or observed response behaviour |

**FAIL this gate if:** A bug is assigned P0 based on assumption rather than confirmed evidence.
Downgrade to the highest priority supported by actual evidence. Add a note: "Upgrade to P0 pending
live verification."

---

### 7B — What counts as a bug worth reporting

Only flag bugs that have PASSED all 5 gates above. Categories:

| Category | Source signal to look for |
|---|---|
| **Wrong HTTP status** | Spec explicitly states "returns 200 on error", "always returns HTTP 200 with success:false" |
| **Missing auth** | Spec states "No explicit authenticate() call", "uses MedusaRequest not AuthenticatedMedusaRequest", "AUTHENTICATE=false" |
| **SQL injection risk** | Spec notes "NOT parameterized", "interpolated directly into raw SQL", "SQL injection risk" |
| **Race condition** | Spec notes "no row locking", "race condition possible", "deferred fix", "multi-device concurrent" |
| **Data loss / wrong filter** | Spec notes equality filter drops NULLs, "known bug", records silently excluded |
| **Business logic flaw** | Spec documents field is "required" but no enforcement, or wrong priority documented |
| **Broken feature** | Spec notes params read from wrong source, update "does NOT send" certain fields |
| **Dev endpoint in prod** | Spec explicitly notes no auth, no env guard, "testing/dev endpoint" |
| **Hardcoded values** | Spec says "hardcoded 18%", "defaults to X regardless of config" |
| **Explicit known bugs** | Spec uses words: "known bug", "TODO", "likely unintentional", "deferred fix", "noted in code" |

---

### 7C — Bug entry format

Every bug that passes the 5 gates must use this exact structure:

```markdown
### BUG-XXX — `METHOD /path` — Short title
**Priority:** P0/P1/P2/P3 | **Type:** Category
**False Positive Gates:** ✅ Source Evidence | ✅ Reproducible | ✅ Code-level | ✅ Not Duplicate | ✅ Priority Justified

**Source Quote:**
> Exact words from the API spec/notes that confirm this bug exists.
> e.g. "No explicit authenticate() call visible — uses MedusaRequest"

**Description:**
2–4 sentences explaining root cause, referencing the specific field/condition/pattern confirmed
by the source quote above.

[Optional — only include if routing/infra blocked live testing]
> ⚠️ Investigation Note: [What was observed in live testing and why it does not disprove the code bug]

**Steps to Reproduce:**
Pre-condition: [exact state/data required — be specific]

1. [Action with exact method, URL, headers]
   ```
   METHOD /exact/path
   Header: exact-value
   Body: { "field": "real-looking-value" }
   ```
2. [What to observe — status code, response body field, or DB state]
3. [Comparison or confirmation step]

**Steps to Confirm Impact** *(for P0 security bugs and race conditions only)*:
- After step N, run: `SELECT field FROM table WHERE id = 'value';`
- Expected DB state: [what correct looks like]
- Actual DB state: [what the bug produces]

**Expected:** HTTP `NNN` + `{ "field": "value" }` shape
**Actual:** HTTP `NNN` + `{ "field": "value" }` shape (per source confirmation)

**Impact:**
Concrete consequence for users, reports, or downstream systems. Quantify where possible.
State if this affects financial data, inventory counts, security controls, or audit trails.

**Fix Recommendation:**
One concrete, code-level action. Reference the pattern to change (e.g. "change MedusaRequest
to AuthenticatedMedusaRequest and add authenticate() middleware to the route export").
```

---

### 7D — Evidence quality tiers

Every bug entry gets an evidence tier stamp. This tells readers how confident the report is
and whether live verification is still needed.

| Tier | Label | Meaning | When to use |
|---|---|---|---|
| **T1** | `✅ Source-Confirmed` | Bug confirmed by explicit quote from API spec/notes | Default for all spec-sourced bugs |
| **T2** | `⚠️ Source-Confirmed, Live-Blocked` | Code bug confirmed by spec; live test blocked by infra/env (e.g. CDN 405, missing test data) | Use when UAT gave a routing error but spec quote still confirms the code issue |
| **T3** | `🔍 Needs Live Verification` | Bug inferred from spec behaviour but not explicitly stated; requires a real request to confirm | Use sparingly — only when the spec implies but does not state the bug |

**T3 bugs must include a "Verification Request" block:**
```markdown
**Verification Request:**
Before treating this as confirmed, run the following and share the response:
METHOD /path
Headers: ...
Body: ...
```

**Never report a T3 bug at P0 or P1** — downgrade to P2/P3 until live verification confirms severity.

---

### 7E — Steps to Reproduce quality rules

- **Use real-looking values** — never `{id}`, `YOUR_VALUE`, `<token>`. Use `"RFID-LCV-001"`, `"STORE_001"`, `"' OR 1=1 --"`, `"MOKOBARA_0013"`
- **Start from a known state** — state the pre-condition explicitly: what record must exist, what drawer status must be set, what role the token must have
- **Be deterministic** — steps must produce the same result every time they are followed, by any developer on the team
- **Race conditions** — explicitly state: "Send both requests within 100ms using `Promise.all`" — never say "send simultaneously"
- **Filter bugs** — include the DB query to verify: `SELECT * FROM table WHERE field = 'value'`
- **Security bugs** — always include "Steps to Confirm Impact" with a DB or state verification query
- **Infrastructure blocks** — document the observed response (status, body) then explain why the code bug still exists independent of the infra response
- **Intermittent bugs** — note: "Observed N out of M attempts under condition X" — never omit reproduction frequency for non-deterministic bugs

---

### 7F — False positive example (what NOT to report)

```
BAD — fails Gate 1 (no source evidence):
"POST /admin/orders likely doesn't validate the total field — most APIs don't"
→ DISCARD. No spec note confirms this. Assumption only.

BAD — fails Gate 3 (infrastructure artefact only):
"BUG: POST /admin/rfid/test-receive returns 405"
→ DISCARD as written. The 405 is a CDN artefact. The real bug is the missing auth in code,
  which is confirmed by the spec note "uses MedusaRequest". Report the code bug with T2 tier,
  include the 405 as an Investigation Note, not as the bug itself.

BAD — fails Gate 5 (unjustified P0):
"The /admin/products/:id endpoint probably has an IDOR vulnerability" assigned P0
→ DOWNGRADE to P3 or discard. No spec note confirms IDOR. Cannot be P0 without confirmation.

GOOD — passes all 5 gates:
Source quote: "store_id is NOT parameterized — SQL injection risk"
Bug: GET /admin/sales-target/debug → SQL injection via store_id
Evidence tier: T1 Source-Confirmed
Priority: P0 (confirmed SQLi vector from spec)
→ REPORT with full entry.
```

---

### 7G — Priority assignment

| Priority | Required confirmed evidence |
|---|---|
| **P0** | Explicit auth bypass in spec OR explicit SQLi note in spec OR confirmed data corruption path |
| **P1** | Explicit data loss note OR documented broken core workflow OR confirmed race condition on write path |
| **P2** | Explicit wrong status code OR documented missing field on update OR confirmed wrong filter |
| **P3** | Explicit minor inconsistency OR cosmetic/performance note OR dev-tooling-only impact |

---

## Output Checklist (verify before returning)

- [ ] Every TC has unique TC_ID with method prefix (`API_GET_`, `API_POST_`, etc.)
- [ ] P0 cases exist: at least 1 happy path + 1 unauth test per endpoint
- [ ] P1 cases cover every required field with a missing-field test
- [ ] If cart / line-item endpoints present: cart-negative cases included (neg/zero qty, above max limit, OOS add, invalid SKU, client total/price tampering, freebie / excluded / mystery-box exclusions)
- [ ] P2 cases include at least 2 boundary/edge scenarios
- [ ] P3 cases include at least 1 security test (injection or IDOR)
- [ ] Always-on security cases present: BOLA + BFLA (P0), excessive data exposure + rate limit (P1), security misconfig (P2)
- [ ] JWT attack cases included when auth is JWT-based; conditional cases (SSRF, NoSQL/command injection, XXE, SSTI, GraphQL, CSRF, unsafe consumption) included only when the feature is present
- [ ] Access-control security cases (BOLA/BFLA) marked P0 and note that two identities (User A + User B) are required as test data
- [ ] Expected Status is a specific HTTP code, not a range
- [ ] Apps Script uses `setValues()` 2D array, has priority color-coding, no `setFrozenColumns(0)`
- [ ] Playwright spec has `request` fixture, test title includes TC_ID + Priority
- [ ] Security tests assert `status !== 500`
- [ ] Multi-endpoint summary table generated if input has >1 endpoint
- [ ] Notable Bugs section present — even if empty ("No notable bugs identified")
- [ ] Every reported bug passed all 5 false positive gates (Source, Reproducible, Code-level, Not-Duplicate, Priority-Justified)
- [ ] Every bug has: Source Quote, False Positive Gates stamp, Evidence Tier, Description, Steps to Reproduce, Expected, Actual, Impact, Fix Recommendation
- [ ] No bug is reported based on assumption alone — every one traces to a spec quote or explicit note
- [ ] T3 bugs are never assigned P0 or P1 — downgraded until live verification
- [ ] Infrastructure artefacts (CDN errors, DNS issues) are Investigation Notes inside a bug entry, never the bug itself
- [ ] Race condition bugs include explicit parallel request setup ("Promise.all within 100ms")
- [ ] P0 security and race condition bugs include "Steps to Confirm Impact" with DB/state verification query

---

## Reference Files

- `references/http-status-guide.md` — Full matrix of HTTP status codes per method + common API error patterns
- `references/security-test-payloads.md` — Ready-to-use payloads for SQLi, XSS, IDOR, Mass Assignment, path traversal, oversized body, auth edge cases
- `references/owasp-api-security.md` — Full OWASP API Top 10 (2023) method set: BOLA, BFLA, excessive data exposure, rate limiting, sensitive-flow abuse, SSRF, misconfig, shadow APIs, unsafe consumption, JWT attacks, NoSQL/command injection, XXE, SSTI, GraphQL, CSRF, TLS, fuzzing — each with payload, assertion, priority, and trigger condition

Read these when generating P0–P3 Security cases, when the user asks about specific HTTP error handling,
or when writing Steps to Reproduce for security-category bugs.
