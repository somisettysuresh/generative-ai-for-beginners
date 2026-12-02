# TSD: Checkout on Sauce Demo

Base URL: https://www.saucedemo.com. Test accounts come from `.env` (`STANDARD_USER`, `LOCKED_USER`, `USER_PASSWORD`).

## Pages
| Step | URL |
|------|-----|
| Cart | `/cart.html` |
| Your Information | `/checkout-step-one.html` |
| Overview | `/checkout-step-two.html` |
| Complete | `/checkout-complete.html` |

## Element ids (`data-test`)
- Cart: `checkout`
- Your Information: `firstName`, `lastName`, `postalCode`, `continue`, `cancel`, `error`
- Overview: `inventory-item`, `payment-info-value`, `shipping-info-value`, `subtotal-label`, `tax-label`, `total-label`, `finish`, `cancel`
- Complete: `complete-header`, `back-to-products`
- Header: `shopping-cart-badge`

## Totals
- Item total is the sum of the item prices in the cart.
- Tax is about 8% of the item total, rounded to the cent.
- Total is item total plus tax.
- Labels read "Item total: $<amount>", "Tax: $<amount>" and "Total: $<amount>".

## Direct navigation
Opening a checkout URL without signing in redirects to the login page with "Epic sadface: You can only access '/checkout-step-one.html' when you are logged in." (the path matches the page requested).
