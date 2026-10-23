# Release readiness and migration plan

**Status: development and synthetic tests only. Do not deploy or distribute yet.**

## Verified 2026-10-22
- Windows candidate and production-derived Ubuntu test receiver completed isolated Windows-to-Ubuntu HTTP through SSH: Character5 level 1 to 25 to 26, one claim, saved individual token.
- Negative tests covered wrong-character tokens, revoked/unknown tokens, replay, expired claim codes and privacy persistence.
- Discord bot claim format was confirmed as SHA-256 with UTC ISO 8601 timestamps and a 10-minute expiry. Synthetic format worked; full running bot to receiver to Discord UI has not been tested.
- Ubuntu production receiver, database, bot and systemd were not modified. GitHub isolated_receiver.py is NOT the Ubuntu production-compatible receiver.
- Existing production records are disposable test data, but reset must happen during a separately approved coordinated cutover after a fresh SQLite online backup.

## Release blockers (in priority order)
1. **Security: do not put server-wide API_TOKEN in distributed Windows clients.** GitHub's development client and isolated test receiver now support code-only /claim and per-character /character. This is NOT deployed on Ubuntu. Before any internet/public release, bind claims to a specific expected character as part of Discord's flow, add durable/proxy-layer rate limiting, ensure claim ownership and reclaims are Discord-verified, and secure Windows token storage. Local in-memory throttling is a synthetic defense only; it is not sufficient behind a reverse proxy.
2. **Reclaim/reinstall:** support users who lose client_tokens.json without insecure name-only takeover. Test token rotation and revocation.
3. **Production receiver:** version and review the actual production-derived Ubuntu candidate and its database/Discord panel contract. The repository's isolated test receiver is disposable only.
4. **Windows:** standalone executable, then friendly per-user installer/uninstaller, automatic scheduled updates, proper WoW SavedVariables detection, support multiple accounts, beta/Forever transition, minimal logs with secret redaction, and restricted local token storage.
5. **HTTPS:** secure public endpoint and firewall/tunnel rules with rate limiting, request limits and monitoring. Never expose SSH, RDP, raw SQLite or unauthenticated admin API.
6. **Privacy:** define is_public behavior, Discord audience, consent, retention, deletion and lost-device recovery. Test empty guild and several characters per user.
7. **Operations:** fresh SQLite online backup, tested rollback, systemd stop/atomic replace/start, health checks, observed Discord panel, logs, monitoring and data-loss window documentation.
8. **Release:** complete onboarding instructions, package/signing/reputation guidance, checksum verification, clean Windows installs, security verification and explicit final deployment approval.

## Progress
- [x] Synthetic Windows and receiver API integration verified.
- [x] Regression fix for ISO 8601 claim expiry in GitHub isolated receiver (PR #7).
- [x] Prepare gated manual Windows EXE preview build (no automatic publish or deploy).
- [x] Implement and test code-only `/claim` in GitHub's isolated Windows client/receiver; no player-side shared API token.
- [ ] Ensure Discord bot creates character-bound claims and add production-derived receiver compatibility tests, durable rate limiting and robust claim owner verification.
- [ ] Implement Discord-verified reconnection and token rotation.
- [ ] Review and version production-derived receiver.
- [ ] Add Windows installer and background scheduler.
- [ ] Establish HTTPS ingress and validate remote clients.
- [ ] Test real bot claims and Discord panel with an empty DB.
- [ ] Rehearse backup/rollback using disposable files.
- [ ] Obtain explicit consent for production code/service/database replacement.
- [ ] Release once all blockers pass.

## Non-negotiable boundaries
- Preview binaries contain no user data or secrets and must NOT be distributed as production software.
- GitHub workflow has no production deploy and no public Release step.
- Keep the separate PepeFeels/Wow-forever-countdown repository untouched.
- Live Ubuntu service: wow-level-tracker.service; live source: /home/nolo-admin/wow-forever/level-tracker/receiver.py; live SQLite: /home/nolo-admin/wow-forever/level-tracker/guild_levels.db.
- Database rollback may overwrite valid claims and levels written after backup. Stop writes, inspect differences and seek approval before restoring.
