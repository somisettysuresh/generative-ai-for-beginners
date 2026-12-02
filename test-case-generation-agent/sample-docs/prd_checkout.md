# PRD: Checkout on Sauce Demo

## Problem
Shoppers can browse products and fill a cart, but the store has no tested path from cart to a placed order. A broken checkout loses the sale at the last step.

## Goal
A signed-in shopper can turn a cart into a confirmed order in under 2 minutes, with clear feedback when a required detail is missing.

## Requirements
- PR-1 (P1): From the cart, a signed-in shopper can start checkout.
- PR-2 (P1): The shopper enters first name, last name and postal code before seeing the order overview.
- PR-3 (P1): The overview shows the items, the item total, tax and the order total before the shopper commits.
- PR-4 (P1): Finishing the order shows a confirmation and empties the cart.
- PR-5 (P2): The shopper can cancel at any step without placing an order.

## Success measure
95% of checkouts that reach the information form end in a confirmed order.

## Out of scope
- Guest checkout (shoppers who are not signed in).
- Payment and shipping method selection.
- Discount codes.
