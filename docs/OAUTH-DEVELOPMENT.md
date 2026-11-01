# Isolated receiver-owned Discord OAuth implementation

Development only. No deployment, public origin, redirect registration or credentials
were created. Existing Phase 1 and legacy handlers/schema remain unchanged.

## Configuration required before real Discord login

Use a Discord developer application controlled by the project. Configure these
server-only environment variables using a private runtime environment, never source,
release assets, chat, SavedVariables or Windows configuration:

- WLT_DISCORD_CLIENT_ID: application client ID.
- WLT_DISCORD_CLIENT_SECRET: confidential application secret, receiver only.
- WLT_DISCORD_BOT_TOKEN: separate server-only bot credential for fresh member
  lookups. The bot must have access to the configured guild. No bot token belongs
  in Windows, SavedVariables, source, logs or ZIPs. Missing configuration fails
  closed with HTTP 503 on enrollment/rotation/updates.
- WLT_DISCORD_GUILD_ID: the one allowed guild, from trusted server configuration.
- WLT_RECEIVER_ORIGIN: explicit HTTPS origin, no userinfo/path/query/fragment.
- WLT_DISCORD_REDIRECT_URI: exactly that origin followed by /oauth/callback.

Register that exact callback URI in Discord. No real URI is selected in this repo.
Scope: `identify`; membership is verified with the receiver's separate bot
credential. Do not request email or user OAuth guild scopes.
The provider's metadata at
https://discord.com/.well-known/oauth-authorization-server advertises S256 in
code_challenge_methods_supported (verified 2026-10-23). S256 is always used here;
there is no silent downgrade. Use the confidential receiver-owned application,
not a client secret embedded in a public desktop application.
References: https://docs.discord.com/developers/topics/oauth2 and
https://docs.discord.com/developers/resources/guild#get-guild-member.

## Executable development entrypoints

Receiver: .venv/bin/python -B -m receiver.oauth_receiver --db <explicit-phase1-test-db>
--port <explicit-unprivileged-port>. It binds only 127.0.0.1, never creates or
migrates a database, and requires the server configuration above. For manual local
HTTP testing only, --loopback-test requires the exact configured origin to be
http://127.0.0.1:<selected-port>. All other origins require HTTPS and registered
callback configuration. No service was started with real Discord access in testing.
Create disposable Phase 1 databases using the existing explicit test initializer;
never pass a live or legacy database to that helper.

Windows: python windows/browser_client.py --api <explicit-origin> <command>.
Commands: login, enroll --name <name> --realm <realm> [--file <synthetic-file>],
sync [--file <synthetic-file>], rotate --name ... --realm ..., revoke --name ...
--realm ..., logout. Options before the command include --profile <private-dir>
and --loopback-test for explicit HTTP 127.0.0.1 tests only. --help exposes syntax.
Without --file, the existing install-selection module selects SavedVariables.
For the closed BETA use synthetic data; do not point the test API at real user files.
Run as the Windows user, without elevation. DPAPI is required for actual disk
storage; Linux integration tests inject an in-memory synthetic vault. A per-profile
exclusive lock protects CLI operations. A stale lock fails closed and must be
inspected locally, not automatically removed. Existing legacy token files remain
untouched; the new workflow uses oauth_session.dpapi and oauth_characters.dpapi.

## Flow and guarantees exercised by synthetic tests

1. Windows sends a random poll secret and SHA-256 handoff challenge to /oauth/start.
2. It opens the returned same-origin /oauth/browser link. The receiver creates
   independent state, PKCE verifier and HttpOnly/SameSite browser-binding cookie.
3. /oauth/callback requires exact state AND that cookie, claims the callback once,
   exchanges code server-side, fetches /users/@me and the configured guild member,
   matches identity and rejects pending membership. OAuth tokens are revoked and
   discarded after verification; no Discord token reaches Windows or the DB.
4. Windows polls /oauth/handoff with both original secrets. One successful redeem
   returns an opaque receiver session token, lifetime 15 minutes. Pending logins
   expire after five minutes; replay, cross-session secrets and expiration deny.
5. Explicit enrollment validates the entire SavedVariables document first. An
   authenticated receiver principal internally issues/redeems a character-bound
   Phase 1 authorization. Request-supplied Discord identity assertions are ignored.
6. Phase 1 serializes redemption: at most five active registrations, immutable
   original owner, permanent reservation even after inactive history, private
   default and no ownership transfer. No automatic enrollment of other characters.
7. Windows persists the issued character token under DPAPI before sending updates.
   /character checks the token hash, exact identity, active original ownership,
   a fresh server-side Discord membership lookup and integer 1-60 level. BEGIN IMMEDIATE prevents racing decreases; lower levels
   return 409 and preserve data. Equal levels are accepted.
8. /credentials/rotate requires a current owner login and atomically revokes old
   tokens before issuing a replacement. This recovers a lost enrollment reply/vault
   without changing ownership, level or ID. /credentials/revoke disables tokens
   without releasing the reservation. Logout revokes only the receiver login;
   character credentials persist until owner revocation/rotation.

All token-bearing HTTP clients refuse redirects and bound responses. No endpoint
has a production default. HTTP handlers suppress query/body logs, use no-store,
validate Host/Origin, require bounded JSON POSTs, and limit requests in memory.
Do not automatically retry ambiguous enroll, rotation or handoff failures.

## Explicit limits

- OAuth state, sessions and rate limits are bounded single-process memory. Restart
  invalidates logins; multiple worker processes are unsupported. Durable/multiworker
  operation and public-ingress protections require separate work before exposure.
- Membership is rechecked without a positive cache on every character update,
  enrollment and credential rotation. Confirmed nonmember/pending status atomically
  hides all owned characters and revokes their tokens; permanent registrations
  remain. Old sessions/handoffs are invalidated. Rejoin requires a new OAuth login
  as the original owner and credential rotation; visibility stays private.
  Detection is request-driven; no Discord gateway/background polling is running.
  No automatic unregister/reactivation or visibility-consent publishing integration.
- Browser-session links must remain with the initiating user. As with other desktop
  browser-login flows, social engineering or sharing login links is outside state
  and PKCE's protection. No device approval UI or attestation is claimed.
- Original registrations are preserved; no migration/backfill or legacy behavior
  change occurs. Legacy handlers do not gain these security properties.
- Real Discord application configuration, real Windows DPAPI/browser/clean-install
  checks and WoW client compatibility remain unverified. This is a CLI workflow,
  not a background scheduler, installer or distributable BETA package.
- Synthetic tests demonstrate the implemented protocol only, not a real Discord
  login, a game-side ownership proof, or a live Discord panel update.

## Guild-departure enforcement details

receiver/membership.py queries the configured guild member endpoint with the
server-only bot credential. Only HTTP 404 with Discord code 10007 (Unknown Member),
or a valid matching member response explicitly pending screening, confirms lack
of authorized membership. Generic 404, missing guild/access, invalid bot credentials,
malformed/mismatched data, 429, 5xx and network failures never prove departure.
They return HTTP 503 membership_unavailable with bounded Retry-After (1-60 seconds),
without updates or revocations/hiding based on uncertain evidence. No automatic
retries or cached-positive fallback are used. The HTTP client uses a four-second socket timeout and a four-second caller
deadline, rejecting late results. At most eight daemon network lookups may remain
in flight if DNS/HTTP ignores timeouts; additional lookups fail closed immediately.
Late results never modify storage or authorize requests. Threads cannot forcibly
cancel the underlying network stack, but their number and caller wait are bounded.
Successful checks must remain younger than five seconds at transactional writes
and immediately before commit. Enrollment has an optional internal authorize hook
for these checks; default/legacy Phase 1 redemption behavior remains unchanged.

Per-owner striped locks serialize membership-authorized operations in the supported
single process, with a five-second lock acquisition timeout and HTTP 503 on busy.
No Discord network call holds a SQLite write transaction. Departure revocations and expiration of unused enrollment authorizations
persist in the existing DB and survive restart. Transient departure epochs outlive
all OAuth sessions/handoffs and prevent predeparture browser flows from recovering
after rejoin. They are bounded; capacity pressure invalidates transient logins
rather than admitting stale authentication. Multiple receiver processes remain
unsupported; deployment needs a shared ordering strategy before enabling them.

Data reads/writes and capability creation fail closed when live membership cannot
be verified. Local logout and owner-scoped credential revocation validate the
issued session locally and remain available during a Discord outage because they
only remove access. No operation releases or transfers ownership,
reactivates inactive registrations, decreases level, or restores visibility after
rejoin. External Discord identity and membership checks remain mocked in testing.

## Discord guild membership authorization

The configured guild ID `1549012880215638086` is the account-level allow rule;
there is no individual Discord user-ID allowlist or `WLT_ALLOWED_DISCORD_USER_IDS`
setting. OAuth identifies the Discord account, then the receiver's server-only bot
credential checks membership through Discord's guild-member endpoint. The OAuth
scope is only `identify`. The check fails closed on API errors and runs during
OAuth, handoff, and all authenticated data/capability operations. Positive
membership results are not cached. Local logout and owner-scoped credential
revocation are the only membership-check exceptions; both require a valid local
session and only remove access. The bot token remains private in systemd credentials
and must have read access to the configured guild.

Each OAuth identity is checked immediately after server-side `/users/@me`
verification, before handoff. Handoff and every session authorization check the account
and configured guild again. Character tokens are checked against the durable
original registration owner both before membership lookup and inside the write
transaction. Enrollment, updates, rotation/recovery cannot rely solely on
previously issued credentials. Request-supplied user IDs/policy flags
never choose the authenticated principal or alter the policy.

Nonmembers receive generic HTTP 403 responses without account IDs or tokens.
Invalid/revoked credentials remain HTTP 401. Durable character ownership checks
continue to constrain each bearer token to its registered owner. Departure handling
applies only to the confirmed Discord owner. Legacy receiver helpers and the Phase 1
schema remain unchanged; only the supported isolated OAuth adapter enforces this
policy. No active service changed and no real Discord account was configured.
The existing Windows EXE uses the same OAuth callback path and wire protocol; the
origin and callback remain configurable as before. Rate limits are keyed by bounded
login/poll identifiers and digests of validated bearer credentials, not peer IP or
forwarded client headers. The global OAuth-start budget and active-login cap bound
unauthenticated allocation; browser/callback and handoff limits are keyed only
after their random login secrets validate. Per-login polling permits normal
one-second handoff polling. Rate-map keys expire after one minute and the map has a hard 2,048-key
limit; active login and session maps each cap at 1,024. The HTTP server also caps
simultaneous request threads at 32 and drops excess accepted connections. This
contains application work but cannot provide per-public-IP fairness
behind Funnel, so a trusted edge/proxy source mechanism must be evaluated before
public exposure. No Tailscale or public route was changed.
