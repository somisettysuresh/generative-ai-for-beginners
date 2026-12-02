# AUTH-42: Reset password via email

As a registered user who forgot my password,
I want to reset it through a link sent to my email,
so that I can get back into my account without contacting support.

## Acceptance criteria
- AC-1: Given I am on the login page, when I click "Forgot password?", then I see the reset request form.
- AC-2: Given I submit a registered email, then I receive a reset link within 60 seconds.
- AC-3: Given I open a reset link older than 30 minutes, then I see "This link has expired."
- AC-4: Given I set a valid new password, then I can sign in with it and my other sessions are signed out.
- AC-5: Given I submit an unregistered email, then I see the same confirmation message as for a registered email.
