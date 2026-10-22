# Deployment safety rules

This repository is a **development and test workspace**. It does not currently deploy to Windows, Ubuntu or Discord.

## Production boundaries
- Leave `PepeFeels/Wow-forever-countdown` unchanged.
- Do not modify the running Ubuntu receiver, the Discord bot, systemd services, production environment files, or `guild_levels.db` until an explicitly approved deployment.
- Never upload real API tokens, per-character tokens, Discord bot tokens, claim codes, live SavedVariables, production databases, `.env` files, or backups.
- Keep sample fixtures synthetic. Never print tokens or claim codes in CI logs.
- Preserve existing Discord character links and database schema when planning the migration.
- Test authorization, token revocation, and cross-character isolation against an isolated test DB before deployment.

## Proposed rollout
1. Place a reviewed, sanitized version of the Windows candidate in a development branch.
2. Verify beta / Forever SavedVariables selection in `Europe/Stockholm` with a manual override, including transition-day behavior.
3. Add isolated client/receiver tests and enforce them in CI.
4. Test against a disposable receiver and synthetic database.
5. Make verified backups before an explicitly approved production cutover.
6. Roll out the Windows client and receiver in a coordinated, recoverable sequence.

## Current state
Initial repository safety scaffolding only. CI checks code quality, not live services.
