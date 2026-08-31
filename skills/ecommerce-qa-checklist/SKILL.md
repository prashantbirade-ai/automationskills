---
name: ecommerce-qa-checklist
description: >
  Generates comprehensive, structured QA test checklists for e-commerce platforms covering:
  Cart logic (BXAY, BXGY, Tier Pricing), Checkout & Payments, Promo codes & UTM logic,
  Mystery Box / Freebies, Product listing & PDP, and Login & Auth flows. Always use this skill
  when the user asks to generate test cases, checklists, or test suites for any e-commerce
  feature — even partial ones like "give me cart test cases" or "what should I test for checkout".
  Output is always BOTH a Markdown table AND a Google Apps Script that populates a Google Sheet.
  Especially relevant for Shopify/Next.js storefronts, Indian D2C e-commerce platforms, and
  any product with offer/promo/discount logic.
author: Prashant Birade
---

# E-commerce QA Checklist Generator

Generates structured test case checklists for e-commerce platforms.

**Always output TWO formats:**
1. **Markdown table** — for quick review and documentation
2. **Google Apps Script** — ready to paste and run to populate a Google Sheet

---

## Supported Modules

| Module | Trigger Keywords |
|--------|-----------------|
| Cart Logic | cart, BXAY, BXGY, tier pricing, offer, discount, freebies |
| Checkout & Payments | checkout, payment, COD, UPI, order placement |
| Promo & UTM | promo code, coupon, UTM, campaign, auto-apply |
| Mystery Box | mystery box, blind box, collection config |
| Product Listing & PDP | PDP, product page, listing, add to cart, variants |
| Login & Auth | login, signup, OTP, session, logout |

If user doesn't specify modules, **generate for all 6** with a summary count per module.

---

## Test Case Schema

Each test case must have these fields:

| Field | Description |
|-------|-------------|
| `TC_ID` | Format: `MODULE_XXX` e.g. `CART_001`, `AUTH_003` |
| `Module` | One of the 6 modules above |
| `Sub-Feature` | e.g. "BXGY Offer", "OTP Login", "COD Payment" |
| `Test Case Title` | Clear action + expected outcome |
| `Pre-conditions` | What must be true before the test |
| `Test Steps` | Numbered, concise steps |
| `Expected Result` | Specific, assertable outcome |
| `Type` | Positive / Negative / Boundary / Edge |
| `Priority` | P1 / P2 / P3 |
| `Automation Status` | Automatable / Manual Only / Needs Data Setup |

---

## Module-Specific Rules

### Cart Logic (BXAY, BXGY, Tier Pricing)
- Always include: offer applied, offer NOT applied, offer removed on qty change
- Test offer stacking vs. exclusion
- Test price recalculation on qty update and item removal
- Boundary: exactly at threshold qty, one below, one above
- Negative: expired offer, ineligible SKU, out-of-stock item with offer

### Checkout & Payments
- Cover: COD, UPI, Credit/Debit Card, Wallet, EMI (if applicable)
- Test: payment failure → retry, partial payment, price mismatch at checkout
- Address: new address, saved address, invalid pincode
- Edge: session timeout mid-checkout, back button after payment

### Promo Codes & UTM Logic
- Valid code → correct discount applied
- Invalid / expired / already-used code → proper error
- UTM vs. manual promo: which takes priority?
- Auto-apply: triggers on correct URL param, removed on param absent
- Stacking: promo + offer — allowed or blocked?

### Mystery Box
- Collection-level config: enabled vs. disabled state
- UTM-triggered reveal vs. default state
- Out-of-stock Mystery Box behavior
- Add to cart, qty change, remove
- Price display: hidden vs. revealed

### Product Listing & PDP
- Filters & sorting on listing page
- Variant selection (size, shade, pack) → price update
- Add to cart from listing vs. PDP
- Out-of-stock: disabled CTA, back-in-stock notify
- Images, descriptions load correctly

### Login & Auth
- OTP login: valid, invalid, expired OTP
- Social login (if applicable)
- Session persistence: refresh, new tab, browser close
- Logout: session cleared, redirect correct
- Guest checkout → post-order account creation

---

## Markdown Output Format

```markdown
## Module: Cart Logic

| TC_ID | Sub-Feature | Test Case Title | Pre-conditions | Expected Result | Type | Priority |
|-------|-------------|-----------------|----------------|-----------------|------|----------|
| CART_001 | BXGY Offer | Verify BXGY discount applied when qty threshold met | BXGY offer active for SKU_X | Discount line shows correct amount, total updated | Positive | P1 |
...
```

---

## Google Apps Script Output Format

Generate a complete, runnable Apps Script. Follow these rules:

```javascript
function populateQASheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  
  // Always delete existing sheet if present, then recreate
  let sheet = ss.getSheetByName('MODULE_TC');
  if (sheet) ss.deleteSheet(sheet);
  sheet = ss.insertSheet('MODULE_TC');

  // Headers — freeze row 1
  const headers = [
    'TC_ID', 'Module', 'Sub-Feature', 'Test Case Title',
    'Pre-conditions', 'Test Steps', 'Expected Result',
    'Type', 'Priority', 'Automation Status'
  ];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
  sheet.setFrozenRows(1);
  // DO NOT use setFrozenColumns() unless explicitly needed

  // Style headers
  const headerRange = sheet.getRange(1, 1, 1, headers.length);
  headerRange.setBackground('#4A90D9');
  headerRange.setFontColor('#FFFFFF');
  headerRange.setFontWeight('bold');

  // Data rows — use 2D array
  const data = [
    ['CART_001', 'Cart', 'BXGY Offer', 'Verify BXGY discount applied...', 
     'BXGY offer active', '1. Add SKU\n2. Set qty to threshold\n3. Check cart', 
     'Discount applied correctly', 'Positive', 'P1', 'Automatable'],
    // ... more rows
  ];

  if (data.length > 0) {
    sheet.getRange(2, 1, data.length, headers.length).setValues(data);
  }

  // Auto-resize all columns
  sheet.autoResizeColumns(1, headers.length);
  
  SpreadsheetApp.getUi().alert(`✅ ${data.length} test cases added to MODULE_TC sheet.`);
}

// Add to custom menu
function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('QA Tools')
    .addItem('Populate MODULE_TC', 'populateQASheet')
    .addToUi();
}
```

**Critical Apps Script Rules (never violate):**
- Always use `setValues()` with a 2D array — never loop `setValue()` per cell
- Always null-check sheet existence before operations
- Never call `setFrozenColumns(0)` — it throws a runtime error
- Use `\n` for multi-line steps within a cell string
- Each module gets its own sheet tab and its own function
- If generating multiple modules, create one `onOpen()` that adds all items to the menu

---

## Multi-Module Output Structure

When generating all 6 modules:

```
Generated: 6 modules, ~150 test cases total

| Module | Sheet Tab | TC Count | Function |
|--------|-----------|----------|----------|
| Cart | Cart_TC | 30 | populateCartTC() |
| Checkout | Checkout_TC | 25 | populateCheckoutTC() |
| Promo/UTM | Promo_TC | 20 | populatePromoTC() |
| Mystery Box | MysteryBox_TC | 15 | populateMysteryBoxTC() |
| PDP/Listing | PDP_TC | 30 | populatePDPTC() |
| Auth | Auth_TC | 20 | populateAuthTC() |
```

Then output: Markdown tables first, then the full combined Apps Script.

---

## Output Checklist (verify before returning)

- [ ] Every TC has a unique TC_ID with correct module prefix
- [ ] Mix of Positive, Negative, Boundary, Edge cases per module
- [ ] P1 cases cover the most critical user flows
- [ ] Apps Script uses `setValues()` with 2D array (not per-cell loop)
- [ ] No `setFrozenColumns(0)` call present
- [ ] `onOpen()` menu includes all module functions
- [ ] Pre-conditions are specific, not vague ("offer is active" not just "setup done")
- [ ] Expected results are assertable (specific values, not "works correctly")

---

## Reference File

- `references/offer-logic-patterns.md` — Deep patterns for BXGY, BXAY, Tier Pricing, UTM stacking
  Read this when generating Cart or Promo test cases for complex offer configurations.
