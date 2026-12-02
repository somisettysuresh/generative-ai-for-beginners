# PRD: Self-service password reset

## Problem
Users who forget their password must contact support, which takes on average 6 hours to resolve and accounts for 22% of support tickets.

## Goal
Let registered users reset their password on their own, by email, in under 5 minutes.

## Requirements
- PR-1 (P1): A "Forgot password?" link is shown on the login page.
- PR-2 (P1): A registered user can request a reset link by entering their email address.
- PR-3 (P1): The reset link is valid for 30 minutes and can be used once.
- PR-4 (P1): The new password must meet the password policy (see FSD).
- PR-5 (P2): After a successful reset, the user is signed out of all other sessions.
- PR-6 (P2): The response to a reset request must not reveal whether an email is registered.

## Out of scope
- Reset by SMS.
- Security questions.
