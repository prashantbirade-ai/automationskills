# Validation Rules Reference

## Product Listing Page

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Product count | Same count on live and preview | Count differs by more than 0 |
| Product images | All images load (HTTP 200) | Any image returns 404 or broken |
| Product titles | Titles match between envs | Title missing or different |
| Product prices | Prices match | Price different or missing |
| Filters | All filter options present and clickable | Filter missing or throws error |
| Sort | Sort dropdown present; changes order | Sort non-functional |
| Pagination | Next/prev works; correct page count | Pagination broken or infinite loop |

## Product Detail Page

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Title | Matches live | Different or missing |
| Description | Matches live | Truncated, missing, or different |
| Images | Gallery loads; zoom works | Broken images, gallery errors |
| Price | Base price matches | Wrong price shown |
| Compare-at price | Shows if product on sale | Missing when it should show |
| Variant options | All variants present | Missing variant(s) |
| Variant price update | Price changes on variant select | Price static or wrong |
| ATC button | Visible, enabled, clickable | Disabled, hidden, or error on click |
| ATC behavior | Item added; cart count increments | Cart not updated |

## Cart

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Items | Correct items in cart | Wrong item added |
| Quantities | Correct qty | Wrong qty |
| Line price | Correct (qty × variant price) | Wrong calculation |
| Subtotal | Sum of all line items | Wrong total |
| Coupon field | Input present | Field missing |
| Valid coupon | Discount applied; total updates | Discount not applied |
| Invalid coupon | Error message shown | Silent fail or wrong behavior |
| Remove item | Item removed; total recalculates | Item stays or total wrong |
| GWP / Freebies | Appears at correct threshold | Not added, wrong item, or wrong threshold |

## Checkout

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Page loads | Checkout page renders | Blank page, redirect error |
| Order summary | Items, qty, price visible | Missing or wrong summary |
| Form fields | All required fields present | Missing fields |
| Payment options | Same options as live | Option missing |
| Discount applied | Coupon discount reflected | Discount lost in checkout |
| GWP in checkout | Freebie item visible | Missing from checkout |

> **Note:** Do NOT submit real orders. Test up to the payment step only.

## Navigation

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Main nav links | All links resolve; correct destination | 404, wrong page, or broken link |
| Footer links | All links work | Any broken link |
| Logo link | Returns to homepage | Error or wrong destination |
| Breadcrumbs | Correct hierarchy shown | Missing or wrong labels |
| Mobile hamburger | Menu opens/closes | Non-functional on mobile |

## Search

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Search box | Present and focusable | Missing or non-interactive |
| Search results | Returns relevant results | Error, no results for known product |
| Empty search | Handled gracefully | Error or crash |
| Search suggestion | Autocomplete works if present on live | Missing if live has it |

## Login / Logout

| Check | Pass Condition | Fail Condition |
|---|---|---|
| Login form | Fields present and submittable | Missing or broken |
| Valid login | Session created; user name shows | Login fails |
| Invalid login | Error message shown | Silent fail |
| Logout | Session cleared; redirected | Session persists or error |
| Gated content | Accessible after login | Blocked after login |
