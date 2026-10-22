# Per-character token migration client (candidate)

This directory contains an **uninstalled test candidate**, not a replacement for the current Windows client.

## Behavior
- Calls the tested install selector in `install_selection.py` to choose the beta or Forever SavedVariables path using Europe/Stockholm dates.
- Reads local SavedVariables and the existing shared token from `server.env`.
- Sends the shared token **only** to `/claim`, if a synthetic/real valid claim entry exists without a stored individual token.
- Saves successful per-character client tokens into local `client_tokens.json`.
- Sends each character's individual token to `/character`; skips characters with no token.
- Never logs claim codes or token values.
- Requires an explicit `WOW_LEVEL_TRACKER_API_BASE`; it intentionally has **no automatic production endpoint**.

## Testing, not deployment
Unit tests use only fake Lua data and a mocked HTTP sender. CI does not have access to any secrets or your game installation.

This candidate **must not** be run against the production receiver until the staged receiver migration has been tested and the user explicitly approves changing Ubuntu production. The current receiver still authenticates `/character` using the shared token, so switching clients prematurely breaks updates.

Server/Discord production code, database, systemd services, countdown and user Windows installation remain unchanged. Never commit `server.env`, `client_tokens.json`, real SavedVariables, tokens, claim codes, or production databases.

After tests pass, review the staged receiver contract and conduct synthetic end-to-end tests against an isolated receiver/database before requesting explicit approval for any Linux deployment.
