# Discord guild membership authorization review — 2026-11-01

## Scope

Development-only update to the isolated OAuth receiver. The authorized guild is
`1549012880215638086`. No live Discord credential, active service, Linux host,
Tailscale route, Funnel route, firewall, Home Assistant, GuildOS, or Windows
installer was changed. No commit or release was created.

## Changes

- Removed `WLT_ALLOWED_DISCORD_USER_IDS` and per-user policy from receiver config,
  authorization checks, staging template, docs, and synthetic workflow tests.
- Pinned receiver configuration to the one authorized Guild ID. Any other value
  fails configuration validation.
- OAuth now requests only `identify`. After `/users/@me`, the receiver verifies
  that exact user through Discord's guild-member API with its server-only bot
  credential. Nonmembers are denied; API errors and uncertain responses fail
  closed. Positive membership is not cached.
- Handoff repeats the membership check before issuing a session. Every authenticated
  session operation verifies membership, as do character-token sync operations.
  Existing character ownership and bearer-token checks remain in force.
- Removed peer-IP rate attribution from the OAuth handler. Limits are keyed by a
  global bounded OAuth-start budget, bounded browser/callback budgets, a verified
  login/poll secret pair, and digests of valid session or character bearer tokens.
  No `Forwarded`, `X-Forwarded-For`, or client-supplied address header is trusted.
- Bounded the OAuth HTTP server to 32 request threads (and a fixed accept backlog);
  new connections are dropped when all worker slots are occupied.
- Separated local validation of an issued session from live membership checks.
  Local logout and owner-scoped credential revocation work during Discord API
  outages; data access, enrollment, rotation, visibility and other writes still
  require fresh membership.
- The receiver origin and `/oauth/callback` validation remain unchanged; no Windows
  client URL or installer change was needed.

## Verification

Synthetic tests cover an allowed guild member who is not the former pilot ID,
nonmember denial, departure invalidation, Discord membership API failure, invalid
bearer rejection, forged request identity, wrong configured Guild ID, ownership
checks, and rate-limit identity. No real Discord request was made.

Executed results:

- `test_guild_membership_authorization.py`: 12 tests passed, including hard rate-map
  cap/expiry, invalid-ID quota isolation, no forwarded-header attribution and
  bounded HTTP worker behavior.
- `test_guild_departure.py`: 28 tests passed, including offline local logout,
  owner-scoped credential revocation, fail-closed writes, Discord transport/error
  cases and departure/rejoin handling.
- `test_oauth_workflow.py`, excluding only
  `test_actual_windows_dpapi_login_enroll_sync`: 29 tests passed.
- Python syntax compilation for receiver and focused tests: passed.
- The excluded DPAPI integration test failed to persist encrypted profile data in
  this local test execution context (`WorkflowError: Cannot save encrypted
  profile`). It was not changed by this authorization work and remains unverified
  here. The full Windows DPAPI path should be checked in a normal interactive
  Windows user session before deployment.
- Offline staging-package source closure/template/smoke validation passed after
  the final receiver changes, using only a temporary synthetic archive.

## Abuse and bounded resource review

The OAuth receiver's rate dictionary expires keys after 60 seconds and refuses new
keys at 2,048 entries. Start uses one fixed global key. Browser and callback keys
are added only after their valid login ID/state/cookie match. Handoff rate keys are
added only after a live login ID, poll secret and verifier match;
session keys are added only after a session is found; character-token keys are
added only after the database confirms a live token. Login/session maps cap at
1,024 each, departures at 2,048 with expiry, membership requests at eight in
flight, and HTTP request workers at 32. This prevents unbounded identifier churn.
The shared anonymous budgets remain exhaustible, so they can temporarily block
legitimate logins. Public exposure needs an additional defense that does not trust
HTTP forwarding headers: either benchmark a nonce-bound proof-of-work challenge
for OAuth start, or put a local proxy behind Funnel's TLS-terminated TCP mode with
PROXY protocol v2 and rate-limit the authenticated source address there. Verify
the trust boundary so only the Funnel daemon can reach that proxy listener.

## Isolated staging decision and route plan

**Conditional GO for tailnet-only staging; NO-GO for public Funnel today.** Before
staging, verify the active systemd unit uses the reviewed `LoadCredential=` entries,
the environment file contains only nonsecret IDs/origin/callback, the private
credential files are root-owned and mode `0600`, the receiver binds loopback, and
the database contains synthetic-only records. Verify the bot can read a specific
member in the authorized guild without granting Administrator, moderation,
channel, or role-management permissions. The Discord endpoint for fetching one
member does not list a permission requirement; the separate list-members endpoint
is the one documented as requiring the privileged `GUILD_MEMBERS` intent. No bot
intent needs enabling for the single-member lookup.

For a later approved 8443 cutover:

1. Record `tailscale version`, `tailscale serve status --json`,
   `tailscale serve get-config --all`, and `tailscale funnel status --json`.
   Save the current config and verify 443 still targets Home Assistant at
   `127.0.0.1:8123`, 8443 is the existing private route, and 10000 remains private.
2. Prepare a separate loopback staging receiver on `127.0.0.1:18870`, a fresh
   synthetic-only database, credentials through systemd `LoadCredential`, and
   origin/callback set to the existing 8443 HTTPS origin. Do not expose the
   existing pilot database or service.
3. During a planned 8443-only maintenance window, temporarily set Serve on 8443
   to `http://127.0.0.1:18870` and validate OAuth, membership, ownership and
   fail-closed behavior from an approved tailnet client. This replaces the
   existing 8443 Serve mapping while keeping it private.
4. Only after separate explicit approval, switch that one port to Funnel using
   `tailscale funnel --bg --https=8443 http://127.0.0.1:18870`. Confirm the CLI
   version's syntax and status; verify 443 and 10000 remain unchanged. The same
   port cannot be Serve and Funnel at once.
5. Test externally using synthetic records only. Confirm there is no route to
   SSH, RDP, Home Assistant, administration panels, or other local services.

Rollback only port 8443: run `tailscale funnel --https=8443 off`, then restore
the saved route with `tailscale serve --bg --https=8443 http://127.0.0.1:18868`
(or the exact original target/flags recorded in step 1). Verify Funnel status has
no 8443 route and Serve status matches the saved 8443 target. Compare 443 and 10000
to the saved state. Never run `tailscale funnel reset` or `tailscale serve reset`;
do not remove a global Funnel policy attribute if port 443 depends on it.

## Deployment blockers and risks

- No live deployment verification has occurred. The server-only bot credential
  must be provisioned through the existing private systemd credential mechanism
  and verified against the single-member endpoint for the specified guild. Do not put it in source,
  client configuration, or packages.
- The current Discord membership check is uncached and runs on every authenticated
  call. This is deliberately fail-closed but increases Discord API traffic and
  makes API availability a dependency for data access and capability creation.
  Local logout and owner-scoped credential revocation use a locally validated
  session and remain available during outages because they only remove access.
- Rate limits bound receiver work without trusting proxy headers, but do not
  provide per-public-IP fairness behind Funnel. The global budgets can be consumed
  by an anonymous party and temporarily deny new legitimate OAuth starts. Before
  public exposure, add a challenge/proof-of-work or trusted upstream abuse control,
  and load-test the limits. No Funnel route was activated by this change.
- OAuth callback path remains `/oauth/callback`; the actual configured origin and
  Discord application redirect registration must be verified by the operator in
  the isolated deployment before enabling service traffic.
- A departure is detected when a live check reports nonmembership. If a user leaves
  and rejoins entirely between checks, the receiver sees only current membership
  and cannot know that the departure occurred; the still-valid session will work
  because the account is a current guild member again. If policy requires forced
  reauthentication after every departure even after rejoin, a durable member-remove
  event consumer and privileged member intent are required. Neither is implemented
  or enabled.
