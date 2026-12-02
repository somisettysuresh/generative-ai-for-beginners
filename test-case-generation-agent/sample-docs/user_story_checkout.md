# KAN-6: Check out my cart

| Field | Value |
|-------|-------|
| Type | Story |
| Priority | High |
| Status | Ready for QA |
| Components | Web, Checkout |
| Labels | checkout, saucedemo |

As a signed-in shopper,
I want to check out my cart,
so that I can place my order.

## Acceptance criteria
- AC-1: Given I have items in my cart, when I click "Checkout", then I see the "Checkout: Your Information" form.
- AC-2: Given I leave first name, last name or postal code empty, when I click "Continue", then I see the error for the first empty field and stay on the form.
- AC-3: Given I enter a postal code, it must be 5 to 10 characters long, letters, digits, spaces and hyphens only.
- AC-4: Given I continue with valid details, then the overview shows my items, the item total, tax and the total.
- AC-5: Given I click "Finish", then I see "Thank you for your order!" and my cart is empty.

## Linked issues
- KAN-5 (relates to): Login, inventory, cart, sorting and logout
