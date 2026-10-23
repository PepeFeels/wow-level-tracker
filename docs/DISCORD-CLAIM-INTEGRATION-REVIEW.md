# Discord /claim integration review — 2026-10-23

Source: read-only excerpt of the running Ubuntu bot at `~/wow-forever/level-discord-bot/bot.py`, lines 1–165, supplied by operator. **This file is documentation only; do not patch or restart production.**

## Observed behavior

- `GUILD_ID = 1549012880215638086` and `interaction.guild_id != GUILD_ID` rejects other guilds and DMs.
- `setup_hook` syncs commands to that guild; command registration alone is not an authorization control.
- `/claim` issues `secrets.token_urlsafe(12)`, persists SHA-256 digest in SQLite `claim_codes`, binds `discord_user_id`, expires in 10 minutes, and replies ephemerally.
- `ensure_claim_table` uses `CREATE TABLE IF NOT EXISTS` against the *live* DB. The current code is not safe to copy into disposable tests unchanged.
- The code does not verify `isinstance(interaction.user, discord.Member)` or otherwise confirm guild membership via authenticated Discord context.
- Code issuance does not bind an intended character name and realm; claim redemption and ownership enforcement remain unverified from this excerpt.
- `BOT_TOKEN` is read from environment, not shown in the excerpt.

## Integration requirement (not yet implemented)

1. In a **separate bot staging copy** with a disposable DB, check guild ID, authenticated user ID and verified guild member context before issuing any code; deny when unavailable or Discord lookup fails. Do not trust user-supplied guild/member fields.
2. Retain existing slash command, ephemeral delivery and `/gltclaim` instructions where protocol compatible.
3. Define and test realm+character binding at issuance and at receiver redemption. Do not silently assume that typing a name proves game character ownership.
4. Add staged integration tests for wrong guild, DM, missing member, Discord lookup failure, replay/expiry, wrong realm/name, duplicate claims and ownership takeover.
5. Review actual Windows redemption client and production receiver protocol before changing schema or token format. Avoid accidental migrations or CREATE TABLE against live DB.
6. Review other `bot.py` sections for interactions with the database, panel refresh and command sync before any integration.
7. Deployment to live bot requires separate explicit operator approval and rollback plan.

## Compatibility note

The new `receiver/guild_access.py` and `receiver/claim_issuer.py` are isolated staging helpers, **not** yet wired into the Discord bot. `claim_issuer.py` currently issues generic codes, so character binding is an open release blocker.
