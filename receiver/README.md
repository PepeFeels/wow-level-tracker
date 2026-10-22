# Isolated receiver candidate — NOT production

`isolated_receiver.py` is a test-only HTTP receiver, intended to verify the planned token migration in isolation.

## Protections
- Listens on **127.0.0.1** only (default test port **8768**).
- Requires explicitly configured `WOW_TEST_RECEIVER_DB` and `WOW_TEST_RECEIVER_SHARED_TOKEN`; no production defaults.
- Never runs schema creation automatically. `init_test_db()` is a separate helper **only for disposable test databases**.
- `/claim` needs the shared token plus an unused, unexpired claim code. The hash is looked up in the database.
- Successful claim stores the owning Discord user, invalidates older active tokens for that character and returns a new token **once**.
- `/character` requires the individual token assigned to the exact character and refuses unclaimed characters.
- Only token SHA-256 hashes are stored. Server logs suppress request data.
- GitHub CI tests with synthetic data and an ephemeral HTTP port, never with production secrets.

## Important integration limits
This module was independently implemented from the recorded migration contract; it has **not** been confirmed as a bit-for-bit adaptation of the receiver currently running on Ubuntu. The existing production receiver also contains routes, behaviors, and database assumptions that must be reviewed against this candidate before any deployment.

**Never replace the production receiver or run `init_test_db()` against `guild_levels.db`.**
Preserve the production schema, linked Discord owners, visibility flags and any other existing endpoints. The current Discord bot should remain unchanged.

Before production:
1. Compare this candidate and the current production receiver for API and schema compatibility.
2. Test the actual Windows client against a disposable receiver/database.
3. Verify timestamp formats, required /claim fields and the exact response contract.
4. Make a verified backup with rollback instructions.
5. Request explicit authorization before making any Ubuntu or production changes.

The current task adds GitHub development files only; it does not access the user's Linux server.
