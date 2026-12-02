# TSD: Self-service password reset

## API
### POST /api/auth/password-reset/request
- Body: `{ "email": string }`
- Always returns 202 with an empty body for a well-formed email, whether or not the account exists.
- Returns 400 for a malformed or missing email.
- Returns 429 with a `Retry-After` header after 3 requests per email per rolling hour.

### POST /api/auth/password-reset/confirm
- Body: `{ "token": string, "newPassword": string }`
- 200 on success.
- 400 `PASSWORD_POLICY` if the password fails the policy.
- 400 `SAME_PASSWORD` if it equals the current password.
- 410 `TOKEN_EXPIRED` if the token is older than 30 minutes.
- 410 `TOKEN_USED` if the token was already used or superseded by a newer token.

## Tokens
- 32 random bytes, URL-safe base64, stored only as a SHA-256 hash.
- TTL 30 minutes from creation.
- On success, all refresh tokens for the user are revoked, ending every other session.

## Email
- Sent through the notification service within 60 seconds of the request.
