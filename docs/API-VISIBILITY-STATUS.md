# Visibility status API

`POST /visibility/status` reads the guild-overview visibility for one character.
It does not change visibility, registration, ownership, tokens, or level.

## Request

- `Content-Type: application/json`
- `Accept: application/json`
- `Authorization: Bearer <current client session token>`
- JSON body: `{"name":"...","realm":"..."}`
- Both `name` and `realm` must be valid non-empty text values. Other body fields
  are ignored.

The receiver first authenticates the current session. It then requires the
character row to match that session's Discord owner, the registration's
original owner, and an active registration. It reads through a SQLite
read-only connection. A status query does not perform a Discord-membership
lookup; visibility writes continue to use the existing membership checks.

## Responses

- `200`: `{"status":"visibility_status","visible":true|false}`. `visible`
  is a JSON boolean, not a string or integer.
- `400 invalid_request`: missing or invalid `name` or `realm`.
- `401 unauthorized`: missing, invalid, expired, or revoked session.
- `403 not_owned`: the character is not actively registered to this owner.
- `409 invalid_visibility_state`: stored visibility is outside the supported
  values `0` and `1`.
- `404 not_found`: the receiver does not implement this route.

## Client behavior

The Windows client sends this request before displaying server visibility and
before changing it. An unavailable route or any non-200 response is surfaced as
a `WorkflowError`; the client does not retry automatically. During status
refresh the GUI marks the affected status unavailable and does not persist a
partial cache. A visibility toggle stops before sending its write if this read
fails.

The endpoint and owner/read-only cases are covered by local synthetic receiver
tests. These tests do not probe a live production endpoint.
