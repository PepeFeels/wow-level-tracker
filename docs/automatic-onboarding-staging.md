# Automatic character onboarding — staging verification

Development branch only. **Not approved for production deployment.** No existing
SQLite database is migrated by this change. The isolated receiver is not a
production-ready public HTTP service.

## Registration contract

1. Discord issues a short-lived, single-use code tied to a Discord user.
2. The Windows client reads the addon SavedVariables and submits the code,
   character name, and realm to `POST /claim`.
3. Under `BEGIN IMMEDIATE`, the receiver verifies the code hash, unused
   status and expiry, then checks whether the character is already claimed.
4. For an unknown character, the receiver inserts a row with a permanent
   random 24-character hexadecimal `character_id`, owned by the code's
   Discord user. For an existing unclaimed character, it assigns that owner.
5. The receiver marks the code used and issues a scoped bearer token.
   The server stores only its hash. The Windows client stores the token in
   the DPAPI-protected vault.
6. Subsequent `POST /character` updates require the character's token.

First successful claim wins. The system **cannot prove actual in-game
ownership** from SavedVariables; they can be fabricated. The initial level
and class are recorded on the first authenticated `/character` update.
New rows use the schema default `is_public=1`; review this privacy default
before any public rollout.

## Negative cases to verify

- Invalid, expired or reused code: no new character and no token.
- Existing claimed character: second claimant rejected without consuming
  their otherwise valid code.
- Character token cannot update a different name or realm.
- Concurrent first claims: only one owner and one successful claim.
- Admin reset retains the ID and level but clears ownership and tokens.
- Admin delete removes only the selected character.
- Admin operations require a backup and typed confirmation.

## Local automated tests

On Windows:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

On Ubuntu, in `~/wow-tracker-staging/app` after explicitly pulling the
development branch using the dedicated GitHub SSH key:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Run only against disposable test databases. The existing staging DB predates
the `character_id` schema and must **not** be reused or silently migrated.
Do not restart the receiver on port 8770 or change systemd services without
an explicit deployment plan.

## Production-readiness blockers

- Define and test a backed-up, reversible migration for existing databases.
- Review public/private visibility defaults and Discord consent.
- Add durable audit logging for admin reset/delete and claim activity,
  excluding raw codes and tokens.
- Review HTTPS, reverse-proxy identity-aware rate limits, firewall and
  access controls before exposing an endpoint.
- Review recovery for users who lose their DPAPI vault.
- Verify full Discord code-generation → addon → Windows client → receiver
  workflow with synthetic identities.
- Obtain explicit approval before merging, changing services, or deploying.

## Single-guild launch gate (mandatory, not yet implemented)

The first release is restricted to one explicitly configured Discord guild.
The Discord bot MUST verify membership with Discord for the configured guild
at code issuance time; never trust a user-supplied guild ID or a Discord ID
without authenticated bot context. Only the bot's authenticated command handler
may create claim codes. Reject DM use, other guilds, nonmembers, and failed
membership checks (fail closed). The configured guild ID is deployment config,
not a value hardcoded from a test fixture.

A code binds to the verified Discord user ID, expires quickly, and can be used
only once. The receiver verifies code validity but DOES NOT independently
verify current Discord membership. Define whether leaving the guild revokes
existing tokens and implement that policy before launch. A claim code is not
proof of in-game character ownership; add a moderator approval / dispute path
before member-wide publication.

Release gate: automated negative tests for outsider, wrong guild, DM,
Discord API failure, expired/replayed code, and attempted cross-character
updates. Verify a real Discord bot -> Windows client -> receiver round trip
in isolated staging. Do not expose the localhost-only isolated receiver as
a public service, and do not merge or deploy without explicit approval.
