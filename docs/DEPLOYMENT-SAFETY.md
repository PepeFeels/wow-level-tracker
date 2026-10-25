# Deployment safety rules

This repository is a **development and test workspace**. It does not currently deploy to Windows, Ubuntu or Discord.

## Production boundaries
- Leave `PepeFeels/Wow-forever-countdown` unchanged.
- Do not modify the running Ubuntu receiver, the Discord bot, systemd services, production environment files, or `guild_levels.db` until an explicitly approved deployment.
- Never upload real API tokens, per-character tokens, Discord bot tokens, claim codes, live SavedVariables, production databases, `.env` files, or backups.
- Keep sample fixtures synthetic. Never print tokens or claim codes in CI logs.
- The owner has confirmed existing production rows are disposable test data, but any reset must be part of an explicitly approved migration after a verified backup.
- Preserve the live database schema and Discord panel behavior until the migration is tested.
- Never distribute the current common API_TOKEN inside guild members' clients.
- Test authorization, token revocation, and cross-character isolation against an isolated test DB before deployment.

## Proposed rollout
1. Place a reviewed, sanitized version of the Windows candidate in a development branch.
2. Verify the permanent `_forever_` default, custom installation-root and exact-file overrides, multiple-account refusal, and the missing-file path message.
3. Add isolated client/receiver tests and enforce them in CI.
4. Test against a disposable receiver and synthetic database.
5. Make verified backups before an explicitly approved production cutover.
6. Roll out the Windows client and receiver in a coordinated, recoverable sequence.

## Current state
Build 6 has been used for a controlled production pilot. Build 7 is a separate
Windows-client candidate and has not been deployed. This repository contains
the integrated client and receiver source, but the production receiver and its
database remain outside this workspace. No service restart, production write,
or Build 7 deployment is part of these source changes. See [release plan](RELEASE-PLAN.md)
for blockers and next steps. GitHub CI checks code; it does not verify live
services or authentic WoW SavedVariables.
