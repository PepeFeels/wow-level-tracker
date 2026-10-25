# Per-character token migration client (candidate)

This directory contains an **uninstalled test candidate**, not a replacement for the current Windows client.

## Behavior
- Calls the fixed WoW Forever selector in `install_selection.py`; its default root is the `_forever_` installation and it has no date-based switching.
- Reads only local SavedVariables and per-character tokens. Does **not** read or require a server-wide API token.
- Sends an unexpired single-use Discord claim code to `/claim` **without a bearer token**, if a matching character entry exists without a stored individual token.
- Saves successful per-character client tokens into local `client_tokens.json`.
- Sends each character's individual token to `/character`; skips characters with no token.
- Never logs claim codes or token values.
- Requires an explicit `WOW_LEVEL_TRACKER_API_BASE`; it intentionally has **no automatic production endpoint**.

## Testing, not deployment
Unit tests use only fake Lua data and a mocked HTTP sender. CI does not have access to any secrets or your game installation.

This candidate **must not** be run against the production receiver. The live receiver still expects the old shared-token protocol on `/claim` and `/character`. The new code-only protocol exists only in GitHub's isolated receiver; the actual Ubuntu production-derived candidate requires separately reviewed changes and an approved coordinated cutover.

Server/Discord production code, database, systemd services, countdown and user Windows installation remain unchanged. Never commit `server.env`, `client_tokens.json`, real SavedVariables, tokens, claim codes, or production databases.

After tests pass, review the staged receiver contract and conduct synthetic end-to-end tests against an isolated receiver/database before requesting explicit approval for any Linux deployment.
