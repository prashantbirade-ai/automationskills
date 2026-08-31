# Ecommerce Selectors Reference

Common CSS selectors for Shopify and general ecommerce sites.
Adapt these to the specific site's DOM if they don't match.

## Navigation
```css
nav, header nav, .nav, .navigation, [role="navigation"]
.nav__link, .header__nav a, nav a
.hamburger, .nav-toggle, [aria-label="Menu"]
.footer a, footer nav a
```

## Search
```css
input[type="search"], .search__input, #search, [name="q"]
.search-results, .predictive-search, .search__results
```

## Product Listing
```css
.product-card, .product-item, .grid__item, [data-product-id]
.product-card__title, .card__title
.product-card__price, .price, .money
.product-card__image img, .card__media img
.collection__filters, .facets, [id*="filter"]
.sort-by, [name="sort_by"]
.pagination, .pagination__next, [aria-label="Next page"]
```

## Product Detail
```css
h1.product__title, .product-single__title, [itemprop="name"]
.product__price, .price__regular, [itemprop="price"]
.product__compare-price, .price__compare, .price--on-sale s
.product__description, [itemprop="description"]
.product__media img, .product-single__media img
/* Variants */
.product__variants, .variant-input-wrap
select[name="id"], .variant-radios, .swatch
/* ATC */
button[name="add"], .btn-add-to-cart, [data-action="add-to-cart"]
```

## Cart
```css
.cart, .cart__items, #cart
.cart__item, .cart-item
.cart__item-title, .cart-item__title
.cart__item-price, .cart-item__price .money
.cart__item-quantity input, [name="updates[]"]
.cart__subtotal, .totals__subtotal .money
/* Coupon */
input[name="discount"], .discount-code input, #checkout_reduction_code
button[name="apply"], .apply-coupon-btn
.cart__discount, .discount-applied
/* Remove */
.cart__remove, [href*="/cart/change"], [data-quantity="0"]
```

## GWP / Freebies
```css
.gwp, .free-gift, [class*="gift"], [class*="freebie"]
.cart-drawer__gwp, .cart__gift-product
```

## Cart Drawer (if applicable)
```css
.cart-drawer, #cart-drawer, [id*="cart-drawer"]
.cart-drawer__close, [aria-label="Close cart"]
.cart-notification, .added-to-cart
```

## Checkout
```css
.order-summary, #order-summary
.product-thumbnail, .checkout-product
.payment-due, .payment-due__price
input[name="email"], #checkout_email
input[id*="first_name"], input[id*="last_name"]
.payment-method-list, [data-select-gateway]
```

## Login / Account
```css
form[action="/account/login"], .login-form
input[name="customer[email]"], input[name="customer[password]"]
button[type="submit"], .customer-login__submit
.customer-name, .account__name, [class*="welcome"]
a[href="/account/logout"], .logout-btn
```

## Error / Success States
```css
.errors, .error-message, .alert--error, [role="alert"]
.notice, .success, .alert--success
.form-status, .cart__errors
```

## Performance Markers
Use `performance.timing` in JavaScript:
```javascript
window.performance.timing.domContentLoadedEventEnd - window.performance.timing.navigationStart
window.performance.timing.loadEventEnd - window.performance.timing.navigationStart
```
