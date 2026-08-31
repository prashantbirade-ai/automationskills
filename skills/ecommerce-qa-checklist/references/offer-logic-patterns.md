# Offer Logic Patterns for E-commerce QA

## BXGY (Buy X Get Y)
- Trigger: add X units of qualifying SKU → Y units auto-added or discounted
- Test matrix:
  - qty = X-1 → no offer
  - qty = X → offer applies
  - qty = X+1 → offer still applies (or applies twice if stackable)
  - Remove item → offer removed
  - Change qty below X → offer removed
- Edge: Y item is out of stock, Y item is itself on another offer

## BXAY (Buy X Amount, get Y% or ₹Y off)
- Trigger: cart value reaches ₹X threshold
- Test matrix:
  - cart = ₹X-1 → no discount
  - cart = ₹X exactly → discount applies
  - cart = ₹X+1 → discount applies
  - Remove item pushing cart below threshold → discount removed
- Edge: cart value includes/excludes shipping, tax

## Tier Pricing
- Multiple tiers: qty 1-2 = ₹500, qty 3-5 = ₹450, qty 6+ = ₹400
- Test every tier boundary (at, just below, just above)
- Mixed SKUs: does tier count apply per-SKU or across cart?
- Tier downgrade: remove items → price recalculates upward

## UTM Priority vs Manual Promo
- UTM offer in URL + no manual code → UTM offer applies
- Manual promo code entered + UTM in URL → which wins? (test both outcomes)
- UTM removed (navigate away) → offer persists or drops?
- Expired UTM campaign → no offer, no error vs. silent fallback

## Auto-Apply Logic
- Correct UTM param present → offer auto-applied on cart load
- Wrong/missing param → no offer, no error shown
- Auto-apply + manual code entered → conflict handling
- Page refresh with param → offer re-applies or persists?

## Offer Stacking / Exclusion
- Two offers on same SKU → only higher value applies (or blocked)
- Site-wide sale + product-level offer → behavior defined?
- Freebie + percentage discount → can both apply?

## Freebie Logic
- Cart qualifies → freebie auto-added to cart
- Freebie should not be removable by user (or shows warning)
- Freebie qty = 1 always (cannot be increased)
- Cart drops below threshold → freebie auto-removed
