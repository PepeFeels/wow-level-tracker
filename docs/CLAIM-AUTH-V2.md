# Claim-code authentication v2 — development contract

**Never deploy this document as implementation instructions without verifying the current live Ubuntu receiver and Discord bot.** The GitHub isolated receiver is a disposable development implementation. Production requires a separate compatibility patch and explicit approval.

## Trust boundaries

- Discord bot: authenticated Discord user requests a one-time pairing code. Bot sees Discord identity, and must generate a cryptographically strong random code. Only SHA-256 digest of code is persisted, with issuer Discord ID, issued/expires dates, intended realm+character and used_at. Deliver code only through the requester-specific interaction, not a public channel.
- WoW addon and local Windows client: the user enters the code in-game; SavedVariables stores it locally. Client submits code and character details via **HTTPS** to POST /claim. The client has NO common server API_TOKEN.
- Receiver: use constant bounded request sizes, hashed lookup, TTL, one-time atomic consume and character-bound ownership policy. Return one newly generated high-entropy individual token to the client only on successful claim. Database stores a token hash.
- Later POST /character: valid active individual bearer token must match exact realm+character, and server checks existing claimed_by. No common token fallback.
- Reverse proxy: HTTPS, per-IP /claim rate limits, request size ceilings, TLS validation, abuse protection and carefully redacted logs. **Do not trust X-Forwarded-For from an arbitrary client.** Establish trust only with a configured reverse proxy.

## Proposed request contract

POST /claim (no Authorization header):

```json
{"name":"Character1","realm":"TestRealm","class":"DRUID","level":25,"code":"<one-time-secret>"}
```

Success HTTP 200:

```json
{"status":"claimed","name":"Character1","realm":"TestRealm","client_token":"<individual-secret>"}
```

POST /character (only individual bearer token):

```http
Authorization: Bearer <character-token>
```

```json
{"name":"Character1","realm":"TestRealm","class":"DRUID","level":26}
```

Success HTTP 200: `{"status":"saved"}`.

Other responses: 400 for invalid payload; 401 for absent/unknown/revoked bearer on /character; 403 for bad/expired claim and cross-character attempts; 409 for used claim; 429 for rate limiting. Do not leak raw codes, tokens, database contents or server stack traces.

## Critical ownership caveat

A random code proves possession of the code, **not** ownership of the named WoW character. Current Discord bot (as previously inspected) generates a generic code, not a code bound to a supplied (realm, character). The isolated receiver currently accepts that generic code for any unclaimed name+realm; this is a development-only gap, not ready for exposure to guild members.

Before deployment, Discord must collect the intended realm+character (or another proven user-to-character binding), persist that binding on the claim record, and receiver must reject any mismatch **before** consuming the code. A client-side editable addon string by itself is not independent evidence of WoW account ownership. Define guild policy and any required manual verification for ownership disputes. Reclaim/rotation only for the existing Discord owner, not merely whoever holds an old character name.

## Rate limiting and persistence

The isolated receiver has an in-memory localhost per-IP attempt limit for synthetic tests. This can be reset by process restart, shares one loopback IP during a proxy test and is not reliable across multiple processes. Production ingress needs rate limiting at the trusted edge or persisted per-user/IP buckets. Ensure 429 uses appropriate Retry-After and do not let attackers lock out an unrelated player. Single-use atomic UPDATE within a DB transaction is the primary replay defense.

## Token storage on Windows

Client currently writes `client_tokens.json` under LOCALAPPDATA. Its chmod 600 fallback is **not** a robust Windows ACL strategy. Before release, store tokens with a restricted per-user Windows ACL or Windows DPAPI and specify backup/recovery semantics. Never put the token in package assets, GitHub Actions, Discord messages, SavedVariables, logs or crash reports. Treat user-supplied config as untrusted.

## Steps before production (none are authorized by this file)

1. Review sanitized actual Ubuntu production-derived receiver against this protocol.
2. Extend/alter Discord bot's claim creation to bind the intended realm+character to Discord identity, without touching active bot until approval.
3. Implement safe reconnect/rotation and server-enforced binding. Ensure old token revoked only on successful issuance and previous owner cannot be overridden by arbitrary code.
4. Add synthetic integration tests for mismatched name/realm, parallel redemption of one code, same-owner rotation, different-owner takeover, expiry, malformed payloads and rate limit behavior.
5. Configure secure ingress and test from a separate Windows machine or isolated tunnel, no shared server secret.
6. Rehearse fresh SQLite online backup, rollback and clean database reset; coordinate receiver/client/Discord deployment.
7. Seek explicit owner approval for production service stop, files replacement and data reset.

## Evidence

GitHub PR #10 adds isolated implementation and unit/HTTP E2E tests. Previous Ubuntu testing with old common-token claim protocol does **not** validate a production code-only receiver. The owner must run renewed Ubuntu staging tests after implementation.
