# FSD: Self-service password reset

## 1. Request a reset
1. The user clicks "Forgot password?" on the login page and lands on /forgot-password.
2. The user enters an email address and clicks "Send reset link".
3. The email field is required and must be a valid email format; otherwise show "Enter a valid email address." under the field.
4. For any well-formed email, show "If an account exists for this email, we've sent a reset link." The same message is shown for registered and unregistered emails.
5. A user can request at most 3 reset links per hour. The 4th request within an hour shows "Too many requests. Try again later." and no email is sent.

## 2. Reset the password
1. The email contains a link to /reset-password?token=<token>.
2. The link expires 30 minutes after it is sent. An expired link shows "This link has expired." with a button "Request a new link".
3. A link that has already been used shows "This link has already been used."
4. Requesting a new link invalidates all earlier links for that user.
5. The form has "New password" and "Confirm password" fields.
6. Password policy: 8 to 64 characters, at least one uppercase letter, one lowercase letter and one digit. The new password must not equal the current password.
7. If the two fields do not match, show "Passwords do not match."
8. On success, show "Your password has been reset." and redirect to the login page after 3 seconds.
