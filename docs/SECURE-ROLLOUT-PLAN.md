# Secure Level Tracker rollout plan — 2026-10-23

> STATUS: DESIGN / PREPARATION ONLY. No production deployment, code changes, credentials or validated integration are implied by this document.

## Non-negotiable boundaries
- Repository: PepeFeels/wow-level-tracker only. Do not modify GuildOS Level Tracker or Wow-forever-countdown.
- Existing Linux services must remain untouched until a separate staging installation is tested and approved.
- No real tokens, SavedVariables, Discord account secrets, IP addresses or personal data in Git.
- Do not merge this branch or publish a release without explicit review.

## Architecture decisions and open dependency
- Windows agent reads only allowlisted WoW addon SavedVariables from user-selected game/account paths, with a strict parser and size limit.
- HTTPS ingest API (FastAPI candidate) on loopback, behind an authenticated public ingress.
- SQLite WAL for small-group storage; migrations and tested online backup; systemd with a dedicated unprivileged service account.
- Discord bot reads stored character state and edits one designated status message, with debouncing and retry/backoff.
- **Blocking**: A permanent no-cost public HTTPS hostname is not yet verified. Cloudflare Quick Tunnels are not a stable production hostname. Do not promise zero-cost permanent Cloudflare Tunnel without a domain; evaluate an actual hostname/provider and terms before selecting.
- Only SSH/RDP over private admin network (Tailscale or equivalent); no public router port forwards. Existing admin access must be verified before changing firewall rules.

## Authentication design
1. Guild member requests short-lived, one-use enrollment code through an authenticated Discord interaction; store hashed code with expiry, attempt counter, Discord user ID and guild ID.
2. Windows agent redeems code over TLS with client-generated public key (preferred), or receives a random per-device bearer secret stored using Windows DPAPI/Credential Manager. Never put shared ingest secrets in the installer.
3. API stores only verifier/hash, key ID, member/device linkage, expiry/revocation status, and audit metadata; allow per-device revocation and re-enrollment.
4. Each submission authenticates device and uses request ID, timestamp, bounded body size and replay defense; validate class, level range, realm, character names and ownership state.
5. Discord account enrollment is **not proof of character ownership**. Design a separate possession challenge using game-supported addon data or a manual moderator approval workflow until a reliable game-side proof is verified. Do not accept arbitrary character names as verified.
6. Per-IP and per-device rate limits, lockout for enrollment brute force, redact Authorization headers, codes, device secrets, WoW paths and account IDs from logs. Retain minimal logs for a documented period.
7. Test missing, expired, replayed, stolen and revoked credentials; unauthorized character claim; duplicate submissions; malformed input; excessive payload; offline retries.

## Staging deployment
- Separate directory/service/database/environment file and Discord test channel from existing services.
- Run as non-root with ProtectSystem=strict, NoNewPrivileges=true, PrivateTmp=true, explicit ReadWritePaths, restrictive file permissions and limited network exposure.
- Bind API to 127.0.0.1; ingress is the only public API entry; enforce HTTPS, rate limiting, request limits and appropriate proxy trust.
- SQLite backup: use sqlite3 backup API or VACUUM INTO rather than copying live WAL database files. Encrypt off-host backups and test restore.
- Add health check, structured redacted logs, log rotation, restart policy, alerting for repeated failures and disk exhaustion.
- Do not modify UFW/SSH/xrdp until connectivity, rollback and out-of-band access are confirmed.

## Windows client requirements
- Build reproducibly in CI; publish only versioned artifacts and SHA-256 checksums, ideally signed.
- Detect supported WoW installation candidates; allow manual selection and multiple installs/accounts. Do not scan unrelated directories.
- SavedVariables can be stale until game logout/reload; do not claim true live tracking before validating game behavior.
- DPAPI-protected per-device credentials; per-user startup (not elevated), single-instance lock, bounded offline queue, exponential backoff and explicit connection state.
- Uninstaller removes scheduled startup, executable and local credentials; offer opt-in removal of local logs/config; server-side device revocation.
- Upgrades preserve safe configuration, verify package integrity and support rollback.

## Verification matrix
- Unit tests: input validation, level bounds, ownership, auth expiry/replay/revoke, idempotency, rate limiting.
- Integration tests: multiple Discord users, multiple characters per user, duplicate names across realms, account switching, bot permissions and message edits.
- Fault tests: game not running, stale SavedVariables, network outage, service restart, database locked, disk full, token revoke, tunnel outage.
- Operations: reboot autostart, backup/restore integrity, log redaction, firewall/admin access, staging-to-prod rollback.
- Release gate: no unresolved high/critical security issues; clean test run, installer smoke test on Windows, recovery rehearsal and explicit owner approval.

## Recommended implementation order
1. Inspect repository tree and tests; inventory existing authentication and runtime components.
2. Define API contract and database migration; implement enrollment and per-device credentials.
3. Implement ownership claim policy, rate limiting, audit redaction and tests.
4. Establish verified stable HTTPS endpoint and isolated staging service.
5. Complete Windows agent, packaging and Discord panel; run end-to-end tests.
6. Write actual install/recovery instructions from verified behavior.
7. Publish candidate release and run a limited pilot; production rollout only after approval.

## Handoff checklist
- [ ] Confirm existing repo implementation and current CI status
- [ ] Implement and test per-device enrollment (no shared API token)
- [ ] Approve and test character ownership verification
- [ ] Validate stable free HTTPS endpoint
- [ ] Configure isolated staging API, DB and bot
- [ ] Validate admin-only SSH/RDP and firewall
- [ ] Build/test Windows installer, autostart, secret storage, uninstall/upgrade
- [ ] Test multiple users, failure recovery, backup and restore
- [ ] Review security, versioned release and rollback
- [ ] Obtain explicit production deployment approval
