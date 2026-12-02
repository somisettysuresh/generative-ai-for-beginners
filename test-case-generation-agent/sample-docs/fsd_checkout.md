# FSD: Checkout on Sauce Demo

## 1. Start checkout
1. On the cart page the shopper clicks "Checkout" and lands on "Checkout: Your Information".

## 2. Your Information
1. The form has three fields: "First Name", "Last Name" and "Zip/Postal Code". All three are required.
2. The shopper clicks "Continue". Fields are validated in order, and only the first problem is shown, in a red banner above the button:
   - First name missing: "Error: First Name is required"
   - Last name missing: "Error: Last Name is required"
   - Postal code missing: "Error: Postal Code is required"
3. The shopper can close the banner with its "X" button.
4. "Cancel" returns the shopper to the cart with its items unchanged.

## 3. Overview
1. "Checkout: Overview" lists every cart item with quantity, name, description and price.
2. It shows payment information "SauceCard #31337" and shipping information "Free Pony Express Delivery!".
3. It shows "Item total", "Tax" and "Total" (see TSD for the calculation).
4. "Cancel" returns the shopper to the products page without placing an order; the cart keeps its items.
5. "Finish" places the order.

## 4. Complete
1. "Checkout: Complete!" shows the heading "Thank you for your order!".
2. The cart badge is cleared.
3. "Back Home" returns the shopper to the products page.
