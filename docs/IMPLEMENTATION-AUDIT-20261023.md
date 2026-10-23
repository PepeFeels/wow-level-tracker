# Implementation audit — 2026-10-23

This review covers selected repository files, not a full security audit or runtime test.

## Existing functionality verified by source inspection
- `receiver/isolated_receiver.py`: disposable SQLite test receiver, loopback-only HTTP, hashed one-time claim codes, per-character random bearer tokens, token revocation on re-claim, bounded request body, basic per-IP claim rate limit.
- `windows/level_client_candidate.py`: parses SavedVariables, claims with one-time code, uploads using per-character token, no shared API token in this candidate.
- `windows/install_selection.py`: chooses beta vs Forever installation based on Stockholm date; stops on Nov 3 transition date; supports explicit path.
- `docs/DEPLOYMENT-SAFETY.md`: prohibits deployment to running services and credentials in repository.

## Critical gaps before any public exposure
1. Claim codes are bound to a Discord user in the database, but the receiver's `/claim` accepts a supplied name and realm. A code alone does not prove game character ownership. A game-supported possession proof or trusted moderation workflow is required.
2. `save_tokens` writes a JSON file. chmod(0600) is not equivalent to Windows DPAPI encryption. Move credentials to Windows Credential Manager/DPAPI before guild distribution.
3. Rate limiting currently covers `/claim` per source IP in process, not `/character`, and resets on restart. Add identity-aware, durable or ingress limits for public service.
4. There is no verified permanent free HTTPS hostname. Do not deploy an unstable Quick Tunnel endpoint.
5. No confirmed production-ready installer, systemd service, recovery rehearsal or release artifact. README correctly describes these as planned.
6. Validate API parsing and body limits with adversarial tests, including slow clients, oversized/stale SavedVariables, duplicate character names across realms and rejected/revoked tokens.
7. Current client prints the selected local SavedVariables path; avoid logging sensitive local paths in distributed builds.
8. `parse_characters` uses regular expressions for a restricted Lua-like structure. Treat input as untrusted and verify actual addon output across supported game versions.

## Next actionable change set
- Add a focused isolated test suite around enrollment, token revocation, wrong-character rejection and malformed requests.
- Implement secure per-device storage and a safe enrollment UX without embedding server-wide secrets.
- Require explicit owner verification before character claims become visible in Discord.
- Establish a stable HTTPS endpoint and isolated staging; test backup/restore before any cutover.

No runtime changes or production security claims are made by this audit.
